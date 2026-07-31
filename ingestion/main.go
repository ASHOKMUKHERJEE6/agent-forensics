package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"

	"github.com/ClickHouse/clickhouse-go/v2"
	"github.com/ClickHouse/clickhouse-go/v2/lib/driver"
)

// Config holds service configuration
type Config struct {
	Port         string
	ClickHouse   string
	BatchSize    int
	BatchTimeout time.Duration
}

// TraceEvent represents a single event from an agent
type TraceEvent struct {
	TraceID      string                 `json:"trace_id"`
	Timestamp    float64                `json:"timestamp"`
	EventType    string                 `json:"event_type"`
	AgentID      string                 `json:"agent_id"`
	AgentVersion string                 `json:"agent_version"`
	Data         map[string]interface{} `json:"data"`
}

// TracePayload represents the incoming JSON batch
type TracePayload struct {
	AgentID string       `json:"agent_id"`
	Traces  []TraceEvent `json:"traces"`
}

// IngestionService manages the batching and DB writes
type IngestionService struct {
	cfg      Config
	db       driver.Conn
	queue    chan TraceEvent
	wg       sync.WaitGroup
}

func NewIngestionService(cfg Config) (*IngestionService, error) {
	conn, err := clickhouse.Open(&clickhouse.Options{
		Addr: []string{cfg.ClickHouse},
		Auth: clickhouse.Auth{
			Database: "default",
			Username: "default",
			Password: "",
		},
		DialTimeout:     time.Second * 10,
		MaxOpenConns:    10,
		MaxIdleConns:    5,
		ConnMaxLifetime: time.Hour,
	})
	if err != nil {
		return nil, fmt.Errorf("failed to connect to ClickHouse: %w", err)
	}

	// Initialize tables if they don't exist
	ctx := context.Background()
	err = conn.Exec(ctx, `
		CREATE TABLE IF NOT EXISTS traces (
			trace_id UUID,
			timestamp Float64,
			event_type String,
			agent_id String,
			agent_version String,
			data String,
			inserted_at DateTime DEFAULT now()
		) ENGINE = MergeTree()
		ORDER BY (agent_id, timestamp)
	`)
	if err != nil {
		// Log the error but continue; the DB might not be up yet in dev mode
		log.Printf("Warning: failed to create table (if ClickHouse is not up yet, this is expected): %v", err)
	}

	svc := &IngestionService{
		cfg:   cfg,
		db:    conn,
		queue: make(chan TraceEvent, 100000), // Buffer for high throughput
	}

	// Start background workers
	for i := 0; i < 5; i++ {
		svc.wg.Add(1)
		go svc.worker()
	}

	return svc, nil
}

func (s *IngestionService) worker() {
	defer s.wg.Done()
	
	batch := make([]TraceEvent, 0, s.cfg.BatchSize)
	timer := time.NewTimer(s.cfg.BatchTimeout)

	flush := func() {
		if len(batch) == 0 {
			return
		}
		
		ctx := context.Background()
		batch_conn, err := s.db.PrepareBatch(ctx, "INSERT INTO traces")
		if err != nil {
			log.Printf("Error preparing batch: %v", err)
			batch = batch[:0]
			return
		}

		for _, e := range batch {
			dataBytes, _ := json.Marshal(e.Data)
			err := batch_conn.Append(
				e.TraceID,
				e.Timestamp,
				e.EventType,
				e.AgentID,
				e.AgentVersion,
				string(dataBytes),
			)
			if err != nil {
				log.Printf("Error appending to batch: %v", err)
			}
		}

		if err := batch_conn.Send(); err != nil {
			log.Printf("Error sending batch to ClickHouse: %v", err)
		} else {
			log.Printf("Flushed %d traces to ClickHouse", len(batch))
		}

		batch = batch[:0]
	}

	for {
		select {
		case event, ok := <-s.queue:
			if !ok {
				flush()
				return
			}
			batch = append(batch, event)
			if len(batch) >= s.cfg.BatchSize {
				flush()
				if !timer.Stop() {
					<-timer.C
				}
				timer.Reset(s.cfg.BatchTimeout)
			}
		case <-timer.C:
			flush()
			timer.Reset(s.cfg.BatchTimeout)
		}
	}
}

func (s *IngestionService) handleIngest(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
		return
	}

	var payload TracePayload
	if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
		http.Error(w, "Bad request", http.StatusBadRequest)
		return
	}

	for _, trace := range payload.Traces {
		s.queue <- trace
	}

	w.WriteHeader(http.StatusAccepted)
	json.NewEncoder(w).Encode(map[string]string{"status": "accepted"})
}

func (s *IngestionService) Shutdown() {
	close(s.queue)
	s.wg.Wait()
	if s.db != nil {
		s.db.Close()
	}
}

func main() {
	cfg := Config{
		Port:         os.Getenv("PORT"),
		ClickHouse:   os.Getenv("CLICKHOUSE_URL"),
		BatchSize:    1000,
		BatchTimeout: 2 * time.Second,
	}
	if cfg.Port == "" {
		cfg.Port = "8080"
	}
	if cfg.ClickHouse == "" {
		cfg.ClickHouse = "127.0.0.1:9000"
	}

	svc, err := NewIngestionService(cfg)
	if err != nil {
		log.Fatalf("Failed to initialize service: %v", err)
	}
	defer svc.Shutdown()

	http.HandleFunc("/ingest", svc.handleIngest)

	server := &http.Server{
		Addr:    ":" + cfg.Port,
		Handler: nil,
	}

	go func() {
		log.Printf("Starting Trace Ingestion Service on port %s", cfg.Port)
		if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("HTTP server error: %v", err)
		}
	}()

	// Graceful shutdown
	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit
	log.Println("Shutting down ingestion service...")

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := server.Shutdown(ctx); err != nil {
		log.Fatalf("Server forced to shutdown: %v", err)
	}
}
