package main

import (
	"context"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"syscall"
	"time"

	"mdreada/internal/server"
	"mdreada/internal/vault"
)

func main() {
	port := flag.Int("port", 0, "TCP port to listen on (0 = random free port)")
	noOpen := flag.Bool("no-open", false, "Do not automatically open the app window")
	theme := flag.String("theme", "vitela", "Initial theme: vitela or tinta")
	mode := flag.String("mode", "read", "Initial mode: read, split, raw, or home")
	flag.Parse()

	target := "."
	if flag.NArg() > 0 {
		target = flag.Arg(0)
	}

	absTarget, err := filepath.Abs(target)
	if err != nil {
		log.Fatalf("invalid path %q: %v", target, err)
	}
	info, err := os.Stat(absTarget)
	if err != nil {
		log.Fatalf("cannot open %q: %v", target, err)
	}

	v, err := vault.New(absTarget)
	if err != nil {
		log.Fatalf("failed to initialize vault: %v", err)
	}

	initialFile := ""
	if !info.IsDir() {
		rel, err := filepath.Rel(v.Root, absTarget)
		if err == nil {
			initialFile = filepath.ToSlash(rel)
		}
	} else {
		_, docs, err := v.ListTree()
		if err == nil && len(docs) > 0 {
			for _, d := range docs {
				if d.Path == "docs/alcala-guide.md" {
					initialFile = d.Path
					break
				}
			}
			if initialFile == "" {
				initialFile = docs[0].Path
			}
		}
	}

	ln, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", *port))
	if err != nil {
		log.Fatalf("failed to listen: %v", err)
	}
	url := fmt.Sprintf("http://%s", ln.Addr().String())
	log.Printf("mdreada serving %s at %s", v.Root, url)

	handler := server.NewHandler(v, server.Config{
		VaultName:    v.Name,
		InitialFile:  initialFile,
		InitialMode:  *mode,
		InitialTheme: *theme,
	})

	srv := &http.Server{Handler: handler}
	go func() {
		if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
			log.Fatalf("server error: %v", err)
		}
	}()

	if !*noOpen {
		openDesktopWindow(url)
	}

	stop := make(chan os.Signal, 1)
	signal.Notify(stop, os.Interrupt, syscall.SIGTERM)
	<-stop

	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	_ = srv.Shutdown(ctx)
}

func openDesktopWindow(url string) {
	if runtime.GOOS == "windows" {
		edgePaths := []string{
			filepath.Join(os.Getenv("ProgramFiles(x86)"), "Microsoft", "Edge", "Application", "msedge.exe"),
			filepath.Join(os.Getenv("ProgramFiles"), "Microsoft", "Edge", "Application", "msedge.exe"),
		}
		for _, p := range edgePaths {
			if _, err := os.Stat(p); err == nil {
				cmd := exec.Command(p, "--app="+url, "--window-size=1440,900")
				if err := cmd.Start(); err == nil {
					return
				}
			}
		}
		_ = exec.Command("rundll32", "url.dll,FileProtocolHandler", url).Start()
		return
	}
	if runtime.GOOS == "darwin" {
		_ = exec.Command("open", url).Start()
		return
	}
	_ = exec.Command("xdg-open", url).Start()
}
