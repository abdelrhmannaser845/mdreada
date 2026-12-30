package server

import (
	"embed"
	"encoding/json"
	"io/fs"
	"net/http"
	"strings"

	"mdreada/internal/vault"
)

//go:embed web/* assets/brand/*
var embeddedFS embed.FS

type Config struct {
	VaultName    string `json:"vaultName"`
	InitialFile  string `json:"initialFile"`
	InitialMode  string `json:"initialMode"`
	InitialTheme string `json:"initialTheme"`
}

func NewHandler(v *vault.Vault, cfg Config) http.Handler {
	mux := http.NewServeMux()

	webSub, _ := fs.Sub(embeddedFS, "web")
	brandSub, _ := fs.Sub(embeddedFS, "assets/brand")

	mux.Handle("/assets/brand/", http.StripPrefix("/assets/brand/", http.FileServer(http.FS(brandSub))))
	mux.Handle("/static/", http.StripPrefix("/static/", http.FileServer(http.FS(webSub))))

	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		data, err := embeddedFS.ReadFile("web/index.html")
		if err != nil {
			http.Error(w, "index not found", http.StatusInternalServerError)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		_, _ = w.Write(data)
	})

	mux.HandleFunc("/api/config", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, http.StatusOK, cfg)
	})

	mux.HandleFunc("/api/tree", func(w http.ResponseWriter, r *http.Request) {
		tree, docs, err := v.ListTree()
		if err != nil {
			writeErr(w, http.StatusInternalServerError, err.Error())
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{
			"vault": v.Name,
			"tree":  tree,
			"docs":  docs,
		})
	})

	mux.HandleFunc("/api/file", func(w http.ResponseWriter, r *http.Request) {
		switch r.Method {
		case http.MethodGet:
			p := strings.TrimSpace(r.URL.Query().Get("path"))
			if p == "" {
				writeErr(w, http.StatusBadRequest, "missing path")
				return
			}
			doc, err := v.ReadFile(p)
			if err != nil {
				status := http.StatusNotFound
				if err == vault.ErrInvalidPath {
					status = http.StatusBadRequest
				}
				writeErr(w, status, err.Error())
				return
			}
			writeJSON(w, http.StatusOK, doc)
		case http.MethodPut:
			var body struct {
				Path    string `json:"path"`
				Content string `json:"content"`
			}
			if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
				writeErr(w, http.StatusBadRequest, "invalid json")
				return
			}
			doc, err := v.WriteFile(body.Path, body.Content)
			if err != nil {
				status := http.StatusInternalServerError
				if err == vault.ErrInvalidPath {
					status = http.StatusBadRequest
				}
				writeErr(w, status, err.Error())
				return
			}
			writeJSON(w, http.StatusOK, doc)
		default:
			writeErr(w, http.StatusMethodNotAllowed, "method not allowed")
		}
	})

	mux.HandleFunc("/api/render", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost {
			writeErr(w, http.StatusMethodNotAllowed, "method not allowed")
			return
		}
		var body struct {
			Content string `json:"content"`
		}
		if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
			writeErr(w, http.StatusBadRequest, "invalid json")
			return
		}
		res := v.RenderMarkdown(body.Content)
		writeJSON(w, http.StatusOK, res)
	})

	mux.HandleFunc("/api/search", func(w http.ResponseWriter, r *http.Request) {
		q := r.URL.Query().Get("q")
		results, err := v.Search(q)
		if err != nil {
			writeErr(w, http.StatusInternalServerError, err.Error())
			return
		}
		writeJSON(w, http.StatusOK, map[string]any{"results": results})
	})

	return mux
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}

func writeErr(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"error": msg})
}
