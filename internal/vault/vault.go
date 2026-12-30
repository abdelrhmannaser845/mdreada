package vault

import (
	"bytes"
	"errors"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"time"

	"github.com/yuin/goldmark"
	"github.com/yuin/goldmark/ast"
	"github.com/yuin/goldmark/extension"
	"github.com/yuin/goldmark/parser"
	"github.com/yuin/goldmark/renderer/html"
	"github.com/yuin/goldmark/text"
)

var ErrInvalidPath = errors.New("invalid or unsafe path")

var ignoredDirs = map[string]bool{
	".git":         true,
	"node_modules": true,
	"design":       true,
	"internal":     true,
}

type TreeNode struct {
	Name     string      `json:"name"`
	Path     string      `json:"path"`
	IsDir    bool        `json:"isDir"`
	Children []*TreeNode `json:"children,omitempty"`
}

type DocSummary struct {
	Path        string `json:"path"`
	Name        string `json:"name"`
	Folder      string `json:"folder"`
	Words       int    `json:"words"`
	ReadMinutes int    `json:"readMinutes"`
	Modified    string `json:"modified"`
	Excerpt     string `json:"excerpt"`
}

type TOCItem struct {
	Level int    `json:"level"`
	Text  string `json:"text"`
	ID    string `json:"id"`
}

type Backlink struct {
	Path    string `json:"path"`
	Name    string `json:"name"`
	Snippet string `json:"snippet"`
}

type Document struct {
	Path        string     `json:"path"`
	Name        string     `json:"name"`
	Folder      string     `json:"folder"`
	Raw         string     `json:"raw"`
	HTML        string     `json:"html"`
	TOC         []TOCItem  `json:"toc"`
	Words       int        `json:"words"`
	ReadMinutes int        `json:"readMinutes"`
	Modified    string     `json:"modified"`
	Backlinks   []Backlink `json:"backlinks"`
}

type RenderResult struct {
	HTML        string    `json:"html"`
	TOC         []TOCItem `json:"toc"`
	Words       int       `json:"words"`
	ReadMinutes int       `json:"readMinutes"`
}

type Vault struct {
	Root string
	Name string
	md   goldmark.Markdown
}

func New(root string) (*Vault, error) {
	abs, err := filepath.Abs(root)
	if err != nil {
		return nil, err
	}
	info, err := os.Stat(abs)
	if err != nil {
		return nil, err
	}
	if !info.IsDir() {
		abs = filepath.Dir(abs)
	}
	md := goldmark.New(
		goldmark.WithExtensions(extension.GFM),
		goldmark.WithParserOptions(parser.WithAutoHeadingID()),
		goldmark.WithRendererOptions(html.WithUnsafe()),
	)
	return &Vault{
		Root: abs,
		Name: filepath.Base(abs),
		md:   md,
	}, nil
}

func (v *Vault) resolveSafe(relPath string) (string, string, error) {
	clean := filepath.Clean(filepath.FromSlash(relPath))
	if clean == "." || clean == "" || filepath.IsAbs(clean) || strings.HasPrefix(clean, "..") {
		return "", "", ErrInvalidPath
	}
	full := filepath.Join(v.Root, clean)
	rel, err := filepath.Rel(v.Root, full)
	if err != nil || strings.HasPrefix(rel, "..") {
		return "", "", ErrInvalidPath
	}
	return full, filepath.ToSlash(rel), nil
}

func isMarkdown(name string) bool {
	ext := strings.ToLower(filepath.Ext(name))
	return ext == ".md" || ext == ".markdown"
}

func (v *Vault) ListTree() ([]*TreeNode, []DocSummary, error) {
	rootNode := &TreeNode{Name: v.Name, Path: "", IsDir: true}
	dirMap := map[string]*TreeNode{"": rootNode}
	var docs []DocSummary

	err := filepath.WalkDir(v.Root, func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			return nil
		}
		if path == v.Root {
			return nil
		}
		name := d.Name()
		if d.IsDir() {
			if strings.HasPrefix(name, ".") || ignoredDirs[name] {
				return filepath.SkipDir
			}
			rel, _ := filepath.Rel(v.Root, path)
			relSlash := filepath.ToSlash(rel)
			parentRel := filepath.ToSlash(filepath.Dir(rel))
			if parentRel == "." {
				parentRel = ""
			}
			node := &TreeNode{Name: name, Path: relSlash, IsDir: true}
			dirMap[relSlash] = node
			if p, ok := dirMap[parentRel]; ok {
				p.Children = append(p.Children, node)
			}
			return nil
		}

		if !isMarkdown(name) {
			return nil
		}
		rel, _ := filepath.Rel(v.Root, path)
		relSlash := filepath.ToSlash(rel)
		parentRel := filepath.ToSlash(filepath.Dir(rel))
		if parentRel == "." {
			parentRel = ""
		}
		if p, ok := dirMap[parentRel]; ok {
			p.Children = append(p.Children, &TreeNode{
				Name:  name,
				Path:  relSlash,
				IsDir: false,
			})
		}

		data, readErr := os.ReadFile(path)
		if readErr != nil {
			return nil
		}
		info, statErr := d.Info()
		modStr := ""
		if statErr == nil {
			modStr = info.ModTime().Format("Jan 02, 2006")
		}
		raw := string(data)
		words := countWords(raw)
		folderLabel := parentRel
		if folderLabel == "" {
			folderLabel = "root"
		} else {
			folderLabel += "/"
		}
		docs = append(docs, DocSummary{
			Path:        relSlash,
			Name:        name,
			Folder:      folderLabel,
			Words:       words,
			ReadMinutes: calcReadMinutes(words),
			Modified:    modStr,
			Excerpt:     extractExcerpt(raw),
		})
		return nil
	})
	if err != nil {
		return nil, nil, err
	}

	pruneEmptyDirs(rootNode)
	sortTree(rootNode)
	sort.Slice(docs, func(i, j int) bool {
		return docs[i].Path < docs[j].Path
	})
	return rootNode.Children, docs, nil
}

func pruneEmptyDirs(n *TreeNode) bool {
	if !n.IsDir {
		return true
	}
	kept := make([]*TreeNode, 0, len(n.Children))
	for _, c := range n.Children {
		if pruneEmptyDirs(c) {
			kept = append(kept, c)
		}
	}
	n.Children = kept
	return len(n.Children) > 0
}

func sortTree(n *TreeNode) {
	if !n.IsDir {
		return
	}
	sort.Slice(n.Children, func(i, j int) bool {
		if n.Children[i].IsDir != n.Children[j].IsDir {
			return n.Children[i].IsDir
		}
		return strings.ToLower(n.Children[i].Name) < strings.ToLower(n.Children[j].Name)
	})
	for _, c := range n.Children {
		sortTree(c)
	}
}

func (v *Vault) ReadFile(relPath string) (*Document, error) {
	full, relSlash, err := v.resolveSafe(relPath)
	if err != nil {
		return nil, err
	}
	data, err := os.ReadFile(full)
	if err != nil {
		return nil, err
	}
	info, err := os.Stat(full)
	modStr := time.Now().Format("Jan 02, 2006")
	if err == nil {
		modStr = info.ModTime().Format("Jan 02, 2006")
	}
	raw := string(data)
	rendered := v.RenderMarkdown(raw)
	folder := filepath.ToSlash(filepath.Dir(relSlash))
	if folder == "." {
		folder = "root"
	} else {
		folder += "/"
	}
	name := filepath.Base(relSlash)
	backlinks := v.findBacklinks(relSlash, name)

	return &Document{
		Path:        relSlash,
		Name:        name,
		Folder:      folder,
		Raw:         raw,
		HTML:        rendered.HTML,
		TOC:         rendered.TOC,
		Words:       rendered.Words,
		ReadMinutes: rendered.ReadMinutes,
		Modified:    modStr,
		Backlinks:   backlinks,
	}, nil
}

func (v *Vault) WriteFile(relPath, content string) (*Document, error) {
	full, relSlash, err := v.resolveSafe(relPath)
	if err != nil {
		return nil, err
	}
	if err := os.WriteFile(full, []byte(content), 0644); err != nil {
		return nil, err
	}
	return v.ReadFile(relSlash)
}

var glossQuoteRe = regexp.MustCompile(`(?s)<blockquote>\s*<p>\[!(GLOSS|NOTE)\]\s*(.*?)</p>(.*?)</blockquote>`)

func (v *Vault) RenderMarkdown(raw string) RenderResult {
	src := []byte(raw)
	doc := v.md.Parser().Parse(text.NewReader(src))

	var toc []TOCItem
	_ = ast.Walk(doc, func(n ast.Node, entering bool) (ast.WalkStatus, error) {
		if !entering {
			return ast.WalkContinue, nil
		}
		if h, ok := n.(*ast.Heading); ok && h.Level <= 3 {
			id := ""
			if idAttr, found := h.AttributeString("id"); found {
				if b, ok := idAttr.([]byte); ok {
					id = string(b)
				} else if s, ok := idAttr.(string); ok {
					id = s
				}
			}
			toc = append(toc, TOCItem{
				Level: h.Level,
				Text:  extractNodeText(h, src),
				ID:    id,
			})
		}
		return ast.WalkContinue, nil
	})

	var buf bytes.Buffer
	_ = v.md.Renderer().Render(&buf, src, doc)
	renderedHTML := glossQuoteRe.ReplaceAllStringFunc(buf.String(), func(m string) string {
		sub := glossQuoteRe.FindStringSubmatch(m)
		if len(sub) < 4 {
			return m
		}
		kind := strings.ToUpper(sub[1])
		label := "GLOSS · MARGINAL NOTE"
		if kind == "NOTE" {
			label = "NOTE · EDITORIAL"
		}
		return `<div class="gloss-callout"><div class="gloss-label">` + label + `</div><p>` + sub[2] + `</p>` + sub[3] + `</div>`
	})

	words := countWords(raw)
	return RenderResult{
		HTML:        renderedHTML,
		TOC:         toc,
		Words:       words,
		ReadMinutes: calcReadMinutes(words),
	}
}

func extractNodeText(n ast.Node, src []byte) string {
	var out strings.Builder
	for c := n.FirstChild(); c != nil; c = c.NextSibling() {
		if t, ok := c.(*ast.Text); ok {
			out.Write(t.Segment.Value(src))
		} else {
			out.WriteString(extractNodeText(c, src))
		}
	}
	return strings.TrimSpace(out.String())
}

func (v *Vault) findBacklinks(targetRel, targetName string) []Backlink {
	_, docs, err := v.ListTree()
	if err != nil {
		return nil
	}
	stem := strings.TrimSuffix(targetName, filepath.Ext(targetName))
	var links []Backlink
	for _, d := range docs {
		if d.Path == targetRel {
			continue
		}
		full, _, err := v.resolveSafe(d.Path)
		if err != nil {
			continue
		}
		b, err := os.ReadFile(full)
		if err != nil {
			continue
		}
		content := string(b)
		lower := strings.ToLower(content)
		if strings.Contains(lower, strings.ToLower(targetName)) || (len(stem) > 3 && strings.Contains(lower, strings.ToLower(stem))) {
			links = append(links, Backlink{
				Path:    d.Path,
				Name:    d.Name,
				Snippet: d.Excerpt,
			})
		}
	}
	return links
}

func (v *Vault) Search(query string) ([]DocSummary, error) {
	_, docs, err := v.ListTree()
	if err != nil {
		return nil, err
	}
	q := strings.TrimSpace(strings.ToLower(query))
	if q == "" {
		return docs, nil
	}
	var out []DocSummary
	for _, d := range docs {
		if strings.Contains(strings.ToLower(d.Name), q) ||
			strings.Contains(strings.ToLower(d.Path), q) ||
			strings.Contains(strings.ToLower(d.Excerpt), q) {
			out = append(out, d)
		}
	}
	return out, nil
}

func countWords(s string) int {
	return len(strings.Fields(s))
}

func calcReadMinutes(words int) int {
	if words == 0 {
		return 1
	}
	m := int(math.Ceil(float64(words) / 220.0))
	if m < 1 {
		return 1
	}
	return m
}

func extractExcerpt(raw string) string {
	for _, line := range strings.Split(raw, "\n") {
		trimmed := strings.TrimSpace(line)
		if trimmed == "" || strings.HasPrefix(trimmed, "#") || strings.HasPrefix(trimmed, "```") || strings.HasPrefix(trimmed, "|") || strings.HasPrefix(trimmed, "> [!") {
			continue
		}
		trimmed = strings.TrimLeft(trimmed, ">-* ")
		if len(trimmed) > 96 {
			return trimmed[:93] + "..."
		}
		return trimmed
	}
	return "Empty Markdown document."
}
