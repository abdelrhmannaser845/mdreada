package server

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"

	"mdreada/internal/vault"
)

func TestServerEndpoints(t *testing.T) {
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "test.md"), []byte("# Hello\n\nWorld.\n"), 0644); err != nil {
		t.Fatal(err)
	}
	v, err := vault.New(dir)
	if err != nil {
		t.Fatal(err)
	}
	h := NewHandler(v, Config{
		VaultName:    v.Name,
		InitialFile:  "test.md",
		InitialMode:  "read",
		InitialTheme: "vitela",
	})

	for _, path := range []string{"/", "/static/styles.css", "/static/app.js", "/assets/brand/mdreada-logo.png", "/api/config", "/api/tree", "/api/file?path=test.md", "/api/search?q=hello"} {
		req := httptest.NewRequest(http.MethodGet, path, nil)
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		if rec.Code != http.StatusOK {
			t.Fatalf("GET %s returned %d: %s", path, rec.Code, rec.Body.String())
		}
	}

	// Test POST /api/render
	body, _ := json.Marshal(map[string]string{"content": "## Preview\n\nLive text."})
	req := httptest.NewRequest(http.MethodPost, "/api/render", bytes.NewReader(body))
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("POST /api/render returned %d", rec.Code)
	}
}
