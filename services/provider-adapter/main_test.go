package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestProviderHandlerScenarios(t *testing.T) {
	tests := []struct {
		name          string
		scenario      string
		attempt       int
		wantStatus    int
		wantCode      string
		wantReference string
	}{
		{name: "success is accepted", scenario: "success", attempt: 1, wantStatus: http.StatusAccepted, wantReference: "sandbox-message-1"},
		{name: "transient failure is retried", scenario: "transient_once", attempt: 1, wantStatus: http.StatusServiceUnavailable, wantCode: "SANDBOX_TRANSIENT_FAILURE"},
		{name: "transient retry is accepted", scenario: "transient_once", attempt: 2, wantStatus: http.StatusAccepted, wantReference: "sandbox-message-1"},
		{name: "permanent failure is not retryable", scenario: "permanent", attempt: 1, wantStatus: http.StatusUnprocessableEntity, wantCode: "SANDBOX_PERMANENT_FAILURE"},
	}

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			body, err := json.Marshal(sendRequest{
				WorkspaceID: "workspace-1", CampaignID: "campaign-1", MessageID: "message-1",
				ChannelID: "channel-1", Recipient: "demo@example.invalid", Content: "Fictional test message",
				IdempotencyKey: "message-1", AttemptNumber: test.attempt,
			})
			if err != nil {
				t.Fatal(err)
			}
			request := httptest.NewRequest(http.MethodPost, "/internal/v1/messages/send", strings.NewReader(string(body)))
			request.Header.Set("Authorization", "Bearer service-token")
			request.Header.Set("X-Correlation-ID", "correlation-1")
			response := httptest.NewRecorder()
			handler{token: "service-token", scenario: test.scenario}.ServeHTTP(response, request)
			if response.Code != test.wantStatus {
				t.Fatalf("status = %d, want %d; body=%s", response.Code, test.wantStatus, response.Body.String())
			}
			if test.wantCode != "" && !strings.Contains(response.Body.String(), test.wantCode) {
				t.Fatalf("body %q does not contain code %q", response.Body.String(), test.wantCode)
			}
			if test.wantReference != "" && !strings.Contains(response.Body.String(), test.wantReference) {
				t.Fatalf("body %q does not contain provider reference %q", response.Body.String(), test.wantReference)
			}
		})
	}
}

func TestProviderHandlerRequiresServiceToken(t *testing.T) {
	request := httptest.NewRequest(http.MethodPost, "/internal/v1/messages/send", strings.NewReader("{}"))
	response := httptest.NewRecorder()
	handler{token: "service-token", scenario: "success"}.ServeHTTP(response, request)
	if response.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusUnauthorized)
	}
}

func TestProviderHandlerRejectsMalformedContract(t *testing.T) {
	request := httptest.NewRequest(http.MethodPost, "/internal/v1/messages/send", strings.NewReader(`{"message_id":"message-1"}`))
	request.Header.Set("Authorization", "Bearer service-token")
	request.Header.Set("X-Correlation-ID", "correlation-1")
	response := httptest.NewRecorder()
	handler{token: "service-token", scenario: "success"}.ServeHTTP(response, request)
	if response.Code != http.StatusUnprocessableEntity {
		t.Fatalf("status = %d, want %d", response.Code, http.StatusUnprocessableEntity)
	}
}

func TestHealthEndpointsAreAvailable(t *testing.T) {
	tests := []struct {
		path string
	}{
		{path: "/internal/v1/health/live"},
		{path: "/internal/v1/health/ready"},
	}
	for _, test := range tests {
		request := httptest.NewRequest(http.MethodGet, test.path, nil)
		response := httptest.NewRecorder()
		handler{token: "service-token", scenario: "success"}.ServeHTTP(response, request)
		if response.Code != http.StatusOK {
			t.Errorf("%s status = %d, want %d", test.path, response.Code, http.StatusOK)
		}
	}
}

func TestConfiguredScenarioDefaultsAndValidates(t *testing.T) {
	tests := []struct {
		name      string
		value     string
		want      string
		wantError bool
	}{
		{name: "default", value: "", want: "success"},
		{name: "transient scenario", value: "transient_once", want: "transient_once"},
		{name: "permanent scenario", value: "permanent", want: "permanent"},
		{name: "invalid scenario", value: "unknown", wantError: true},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			t.Setenv("SANDBOX_SCENARIO", test.value)
			got, err := configuredScenario()
			if (err != nil) != test.wantError {
				t.Fatalf("error = %v, wantError %t", err, test.wantError)
			}
			if !test.wantError && got != test.want {
				t.Fatalf("scenario = %q, want %q", got, test.want)
			}
		})
	}
}

func TestProviderHandlerRejectsUnknownFieldsAndMissingCorrelation(t *testing.T) {
	valid := `{"workspace_id":"w","campaign_id":"c","message_id":"m","channel_id":"ch","recipient_reference":"demo","content":"fictitious","idempotency_key":"m","attempt_number":1}`
	tests := []struct {
		name       string
		body       string
		correlation string
		wantStatus int
	}{
		{name: "unknown field", body: strings.TrimSuffix(valid, "}") + `,"unexpected":true}`, correlation: "correlation-1", wantStatus: http.StatusBadRequest},
		{name: "missing correlation", body: valid, wantStatus: http.StatusUnprocessableEntity},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			request := httptest.NewRequest(http.MethodPost, "/internal/v1/messages/send", strings.NewReader(test.body))
			request.Header.Set("Authorization", "Bearer service-token")
			if test.correlation != "" {
				request.Header.Set("X-Correlation-ID", test.correlation)
			}
			response := httptest.NewRecorder()
			handler{token: "service-token", scenario: "success"}.ServeHTTP(response, request)
			if response.Code != test.wantStatus {
				t.Fatalf("status = %d, want %d", response.Code, test.wantStatus)
			}
		})
	}
}
