FROM golang:1.23-alpine AS build
WORKDIR /src
COPY services/provider-adapter/go.mod ./go.mod
COPY services/provider-adapter/*.go ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /provider-adapter .

FROM scratch
COPY --from=build /provider-adapter /provider-adapter
EXPOSE 8012
ENTRYPOINT ["/provider-adapter"]
