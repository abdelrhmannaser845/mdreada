package vault

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestVaultOperations(t *testing.T) {
	dir := t.TempDir()
	sub := filepath.Join(dir, "docs")
	if err := os.MkdirAll(sub, 0755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(sub, "alcala-guide.md"), []byte("# Alcalá Guide\n\n## The Five Openings\n\n> [!GLOSS]\n> Quiet note.\n"), 0644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "README.md"), []byte("# Home\n\nSee alcala-guide.md for details.\n"), 0644); err != nil {
		t.Fatal(err)
	}

	v, err := New(dir)
	if err != nil {
		t.Fatalf("New failed: %v", err)
	}

	tree, docs, err := v.ListTree()
	if err != nil {
		t.Fatalf("ListTree failed: %v", err)
	}
	if len(tree) == 0 || len(docs) != 2 {
		t.Fatalf("expected 2 docs, got %d", len(docs))
	}

	doc, err := v.ReadFile("docs/alcala-guide.md")
	if err != nil {
		t.Fatalf("ReadFile failed: %v", err)
	}
	if len(doc.TOC) != 2 {
		t.Fatalf("expected 2 TOC items, got %d", len(doc.TOC))
	}
	if !strings.Contains(doc.HTML, `class="gloss-callout"`) {
		t.Fatalf("expected gloss-callout in HTML, got %s", doc.HTML)
	}
	if len(doc.Backlinks) != 1 || doc.Backlinks[0].Path != "README.md" {
		t.Fatalf("expected backlink from README.md, got %+v", doc.Backlinks)
	}

	if _, err := v.ReadFile("../secret.md"); err != ErrInvalidPath {
		t.Fatalf("expected ErrInvalidPath for traversal, got %v", err)
	}

	results, err := v.Search("alcala")
	if err != nil || len(results) == 0 {
		t.Fatalf("expected search results for alcala, got %d (err=%v)", len(results), err)
	}

	updated, err := v.WriteFile("README.md", "# Updated\n\nNew content.\n")
	if err != nil {
		t.Fatalf("WriteFile failed: %v", err)
	}
	if !strings.Contains(updated.HTML, "Updated") {
		t.Fatalf("expected updated HTML, got %s", updated.HTML)
	}
}
