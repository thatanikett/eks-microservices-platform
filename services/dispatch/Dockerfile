FROM golang:alpine AS builder

WORKDIR /go/src/app

COPY main.go .

RUN go mod init dispatch && go mod tidy && CGO_ENABLED=0 go build -o dispatch .

FROM alpine:latest

WORKDIR /app

COPY --from=builder /go/src/app/dispatch .

CMD ["./dispatch"]
