package main

import (
	"context"
	"crypto/subtle"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"
)

const (
	defaultPort  = "8012"
	defaultToken = "dev_only_internal_service_token_change_me"
)

type sendRequest struct {
	WorkspaceID    string `json:"workspace_id"`
	CampaignID     string `json:"campaign_id"`
	MessageID      string `json:"message_id"`
	ChannelID      string `json:"channel_id"`
	Recipient      string `json:"recipient_reference"`
	Content        string `json:"content"`
	IdempotencyKey string `json:"idempotency_key"`
	AttemptNumber  int    `json:"attempt_number"`
}

type sendResponse struct {
	MessageID         string `json:"message_id"`
	Status            string `json:"status"`
	ProviderReference string `json:"provider_reference"`
	AttemptNumber     int    `json:"attempt_number"`
}

type errorResponse struct {
	Code      string `json:"code"`
	Retryable bool   `json:"retryable"`
}

type handler struct {
	token    string
	scenario string
}

func (h handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet && r.URL.Path == "/internal/v1/health/live" {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok", "service": "provider-adapter"})
		return
	}
	if r.Method == http.MethodGet && r.URL.Path == "/internal/v1/health/ready" {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ready", "provider": "sandbox"})
		return
	}
	if r.Method != http.MethodPost || r.URL.Path != "/internal/v1/messages/send" {
		writeJSON(w, http.StatusNotFound, map[string]string{"detail": "Route not found."})
		return
	}

	if !authorized(r.Header.Get("Authorization"), h.token) {
		writeJSON(w, http.StatusUnauthorized, map[string]string{"detail": "Service authentication required."})
		return
	}
	defer r.Body.Close()
	r.Body = http.MaxBytesReader(w, r.Body, 64*1024)
	var request sendRequest
	decoder := json.NewDecoder(r.Body)
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&request); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"detail": "Invalid provider request."})
		return
	}
	if request.WorkspaceID == "" || request.CampaignID == "" || request.MessageID == "" ||
		request.ChannelID == "" || request.Recipient == "" || request.Content == "" ||
		request.IdempotencyKey == "" || request.AttemptNumber < 1 || request.AttemptNumber > 5 {
		writeJSON(w, http.StatusUnprocessableEntity, map[string]string{"detail": "Invalid provider request contract."})
		return
	}
	correlationID := strings.TrimSpace(r.Header.Get("X-Correlation-ID"))
	if correlationID == "" {
		writeJSON(w, http.StatusUnprocessableEntity, map[string]string{"detail": "X-Correlation-ID is required."})
		return
	}

	if h.scenario == "permanent" {
		slog.Warn("sandbox_provider_result", "message_id", request.MessageID, "campaign_id", request.CampaignID, "workspace_id", request.WorkspaceID, "correlation_id", correlationID, "scenario", h.scenario, "attempt_number", request.AttemptNumber, "status", "FAILED", "error_code", "SANDBOX_PERMANENT_FAILURE")
		writeJSON(w, http.StatusUnprocessableEntity, errorResponse{Code: "SANDBOX_PERMANENT_FAILURE", Retryable: false})
		return
	}
	if h.scenario == "transient_once" && request.AttemptNumber == 1 {
		slog.Warn("sandbox_provider_result", "message_id", request.MessageID, "campaign_id", request.CampaignID, "workspace_id", request.WorkspaceID, "correlation_id", correlationID, "scenario", h.scenario, "attempt_number", request.AttemptNumber, "status", "RETRYABLE_FAILURE", "error_code", "SANDBOX_TRANSIENT_FAILURE")
		writeJSON(w, http.StatusServiceUnavailable, errorResponse{Code: "SANDBOX_TRANSIENT_FAILURE", Retryable: true})
		return
	}
	writeJSON(w, http.StatusAccepted, sendResponse{
		MessageID:         request.MessageID,
		Status:            "ACCEPTED",
		ProviderReference: "sandbox-" + request.MessageID,
		AttemptNumber:     request.AttemptNumber,
	})
	slog.Info("sandbox_provider_result", "message_id", request.MessageID, "campaign_id", request.CampaignID, "workspace_id", request.WorkspaceID, "correlation_id", correlationID, "scenario", h.scenario, "attempt_number", request.AttemptNumber, "status", "ACCEPTED")
}

func authorized(header, token string) bool {
	expected := []byte("Bearer " + token)
	supplied := []byte(header)
	return len(supplied) == len(expected) && subtle.ConstantTimeCompare(supplied, expected) == 1
}

func writeJSON(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}

func configuredScenario() (string, error) {
	scenario := strings.TrimSpace(os.Getenv("SANDBOX_SCENARIO"))
	if scenario == "" {
		scenario = "success"
	}
	switch scenario {
	case "success", "transient_once", "permanent":
		return scenario, nil
	default:
		return "", errors.New("SANDBOX_SCENARIO must be success, transient_once, or permanent")
	}
}

func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})))
	port := os.Getenv("PROVIDER_PORT")
	if port == "" {
		port = defaultPort
	}
	if len(os.Args) == 2 && os.Args[1] == "-healthcheck" {
		client := http.Client{Timeout: 2 * time.Second}
		response, err := client.Get("http://127.0.0.1:" + port + "/internal/v1/health/ready")
		if err != nil {
			os.Exit(1)
		}
		defer response.Body.Close()
		if response.StatusCode != http.StatusOK {
			os.Exit(1)
		}
		return
	}
	token := os.Getenv("INTERNAL_SERVICE_TOKEN")
	if token == "" {
		token = defaultToken
	}
	if token == defaultToken && os.Getenv("APP_ENV") == "production" {
		slog.Error("internal service token must be configured in production")
		os.Exit(1)
	}
	scenario, err := configuredScenario()
	if err != nil {
		slog.Error("invalid sandbox scenario", "error", err.Error())
		os.Exit(1)
	}
	server := &http.Server{
		Addr:              ":" + port,
		Handler:           handler{token: token, scenario: scenario},
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      10 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	go func() {
		<-ctx.Done()
		shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		_ = server.Shutdown(shutdownCtx)
	}()
	slog.Info("provider_adapter_started", "port", port, "scenario", scenario)
	if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
		slog.Error("provider_adapter_failed", "error_type", "http_server")
		os.Exit(1)
	}
}
