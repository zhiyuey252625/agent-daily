"""Agent Daily: a standard-library-only, local daily article reader."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import email.utils
import html
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import re
import secrets
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
USER_AGENT = "AgentDailyReader/1.0 (personal educational RSS reader)"
SOURCES = [
    {"id": "hf", "name": "Hugging Face", "feed": "https://huggingface.co/blog/feed.xml", "home": "https://huggingface.co/blog", "kind": "官方平台博客", "note": "优先官方编辑文章；机构投稿单独标注作者，平台托管不等于独立验证。"},
    {"id": "google", "name": "Google Research", "feed": "https://research.google/blog/rss/", "home": "https://research.google/blog/", "kind": "研究机构博客", "note": "研究团队的一手介绍；实验结论仍需结合论文、代码和评测条件阅读。"},
    {"id": "microsoft", "name": "Microsoft Research", "feed": "https://www.microsoft.com/en-us/research/feed/", "home": "https://www.microsoft.com/en-us/research/blog/", "kind": "研究机构博客", "note": "一手研究介绍；排除播客，优先包含方法、代码或评测的文章。"},
    {"id": "openai", "name": "OpenAI", "feed": "https://openai.com/news/rss.xml", "home": "https://openai.com/news/", "kind": "官方技术博客", "note": "发布方的一手说明；过滤客户故事与纯产品公告，不把厂商声明视为独立证实。"},
]
ALLOWED_HOSTS = {"openai.com", "www.openai.com", "huggingface.co", "research.google", "www.microsoft.com", "microsoft.com"}
UTC = dt.timezone.utc

# These are learning prompts, not generated claims about an article's findings.
TOPICS = [
    ("评测与可靠性", r"\bevals?\b|\bevaluat\w*|\bbenchmark\w*|\bverif\w*", "评测是给 Agent 准备可检查的任务和成功标准。先有标准，才能判断增加工具或修改提示词是否真的有用。", "找出作者怎样定义成功、使用了什么任务，以及有没有失败案例。", "给一个‘查天气’Agent 写下三条验收标准：查对城市、注明日期、工具失败时解释原因。"),
    ("多智能体", r"multi.agent|\bswarms?\b", "多智能体把任务分给多个角色。学习时要同时考虑分工、通信、成本，以及它是否比单个 Agent 更有价值。", "找出角色如何分工、如何传递信息，以及作者有没有与单 Agent 比较。", "用文字设计‘检索者 → 核查者 → 写作者’流程，标出每一步的输入与输出。"),
    ("工具与协议", r"\bmcp\b|tool.call|tool.use|function.call|\btools\b|computer.use", "工具调用让模型请求外部程序做事。执行程序还需要检查参数、权限和返回结果；模型给出调用请求并不代表任务已经成功。", "找出模型与外部工具的边界：谁决定调用、谁执行、谁检查结果？", "设计一个 get_weather(city) 工具，列出正常返回、城市不存在、网络超时三种结果。"),
    ("检索与知识", r"\brag\b|retriev\w*|grounding|knowledge", "检索把外部资料带入模型上下文。来源是否可靠、内容是否相关、答案能否回到原文，是学习 Agent 检索时的三个基本问题。", "观察资料从哪里来、怎样被选中，以及最终回答能否追溯到原文。", "选一个问题，列出两个可靠信息源，并写下你会如何核对答案。"),
    ("记忆与成本", r"memory|experience|token.?econom|efficien\w*|\bcost\w*", "Agent 的记忆可以是被保存并在以后取回的信息。记忆有助于复用经验，也可能保存过时内容；评估时需要同时看正确率和资源开销。", "区分作者保存了什么信息、何时取回，以及如何测量 token 开销和任务成功率。", "写一条可复用经验，补上适用条件、失效条件和保存日期。"),
    ("安全与边界", r"secur\w*|privacy|backdoor|injection|safety", "能够调用工具的 Agent 会接触外部内容和真实操作。阅读安全文章时，需要区分不可信输入、模型决策与程序的权限控制。", "找出威胁需要什么前提、影响哪些操作，以及缓解办法是否经过测试。", "为‘读取网页并保存笔记’写出允许的动作，以及需要人工确认的动作。"),
    ("Agent 工作流", r"agent|workflow|orchestrat", "Agent 通常把模型、工具和执行循环连接起来。理解系统时，可以沿着‘任务 → 决策 → 操作 → 反馈 → 停止’逐步观察。", "画出任务从输入到完成的路径，尤其留意停止条件和失败后的处理。", "把‘搜索一篇资料并写笔记’拆成四步，为每一步写出完成条件。"),
]


def now_iso():
    return dt.datetime.now(UTC).isoformat()


def local_today():
    return dt.datetime.now().astimezone().date().isoformat()


def safe_url(url):
    try:
        part = urllib.parse.urlsplit(url)
        return part.scheme == "https" and part.hostname in ALLOWED_HOSTS and not part.username and not part.password and part.port in (None, 443)
    except ValueError:
        return False


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_url(newurl):
            raise ValueError("来源重定向到了白名单以外的域名")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not safe_url(url):
        raise ValueError("来源域名不在白名单内")
    opener = urllib.request.build_opener(SafeRedirect())
    with opener.open(urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml,application/xml,text/html;q=0.9,*/*;q=0.5"}), timeout=12) as response:
        raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("响应超过 5 MB，已跳过")
        # UTF-8 first: a few RSS servers incorrectly declare their encoding.
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            return raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def plain(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def publication_date(value):
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        try:
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (ValueError, TypeError, AttributeError):
            return None
    return (parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed).astimezone(UTC).date()


def classify(title, description=""):
    text = title + " " + description
    hits = [topic for topic in TOPICS if re.search(topic[1], text, re.I)]
    return hits or [TOPICS[-1]]


def parse_feed(xml, source, today):
    root = ET.fromstring(xml)
    results = []
    for item in root.findall(".//item")[:200]:
        title = plain(item.findtext("title"))
        url = (item.findtext("link") or "").strip()
        description = plain(item.findtext("description"))
        published = publication_date(item.findtext("pubDate"))
        if not title or not safe_url(url) or not published:
            continue
        age = (today - published).days
        # No invented dates: ignore undated/future articles and anything >90 days old.
        if not 0 <= age <= 90 or re.search(r"/customer-stories/|/podcast/", url):
            continue
        if not re.search(r"\bagents?\b|agentic|\bmcp\b|tool.call|multi.agent", title + " " + description, re.I):
            continue
        publisher = source["name"]
        kind = source["kind"]
        if source["id"] == "hf":
            path = urllib.parse.urlsplit(url).path.strip("/").split("/")
            if len(path) > 2:
                # Institution-authored posts only; arbitrary platform users are excluded.
                if path[1] not in {"microsoft", "ibm-research", "allenai"}:
                    continue
                publisher = {"microsoft": "Microsoft", "ibm-research": "IBM Research", "allenai": "Allen Institute for AI"}[path[1]]
                kind = "机构署名投稿 · Hugging Face 托管"
        technical = bool(re.search(r"\bhow\b|\bbuild\w*|evaluat|benchmark|research|verif|learning|open.source|framework|workflow|training|memory|security", title + " " + description, re.I))
        if not technical:
            continue
        score = 80 - age * 0.85 + (15 if re.search(r"agent|\bmcp\b", title, re.I) else 0)
        score += 8 if re.search(r"\bhow\b|\bbuild\w*|evaluat|workflow|tool", title, re.I) else 0
        results.append({"title": title, "url": url.rstrip("/"), "published": published.isoformat(), "age_days": age,
                        "source": source["name"], "publisher": publisher, "source_id": source["id"], "kind": kind,
                        "description": description[:1000], "score": round(score, 2)})
    return results


class ArticleParser(HTMLParser):
    """Collect paragraph text within article/main; never execute page content."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.paragraphs = []
        self.current = None
        self.metadata = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta":
            key = attrs.get("property") or attrs.get("name")
            if key:
                self.metadata[key] = attrs.get("content", "")
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(tag)
        if tag == "p" and ("article" in self.stack or "main" in self.stack) and not any(t in self.stack for t in ("nav", "footer", "header", "script", "style")):
            self.current = []

    def handle_endtag(self, tag):
        if tag == "p" and self.current is not None:
            value = plain("".join(self.current))
            if len(value) > 65:
                self.paragraphs.append(value)
            self.current = None
        if tag in self.stack:
            self.stack = self.stack[:len(self.stack) - 1 - self.stack[::-1].index(tag)]

    def handle_data(self, data):
        if self.current is not None and not any(t in self.stack for t in ("script", "style", "nav", "footer")):
            self.current.append(data)


def inspect_article(article):
    parser = ArticleParser()
    parser.feed(fetch(article["url"]))
    paragraphs = list(dict.fromkeys(parser.paragraphs))
    text = " ".join(paragraphs)
    words = len(re.findall(r"\b[\w'-]+\b", text))
    if words < 160 or len(paragraphs) < 3:
        raise ValueError("正文提取不足，无法核验篇幅")
    # The estimate excludes tables, code, diagrams, and hands-on reproduction time.
    minutes = max(1, math.ceil(words / 180))
    if minutes > 15:
        raise ValueError("正文预计超过 15 分钟，跳过长文")
    topic = classify(article["title"], article["description"])
    snippet = next((p for p in paragraphs if re.search(r"\bagent|\bmcp\b", p, re.I) and len(p) <= 800), paragraphs[0])
    excerpt = snippet if len(snippet) <= 650 else snippet[:650].rsplit(" ", 1)[0] + " […]"
    meta_desc = plain(parser.metadata.get("og:description") or parser.metadata.get("description") or "")
    verified = dict(article)
    verified.update({"reading_minutes": minutes, "word_count": words, "excerpt": excerpt,
                     "description": article["description"] or meta_desc[:800], "topics": [t[0] for t in topic[:3]],
                     "guide": topic[0][2], "question": topic[0][3], "exercise": topic[0][4], "verified_at": now_iso(),
                     "score": article["score"] + (10 if minutes <= 8 else 0)})
    return verified


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


class Reader:
    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir) if data_dir else ROOT / "data"
        self.lock = threading.RLock()
        self.status = "idle"
        self.message = ""
        self.warnings = []
        self.source_status = []
        self.updated_at = None
        self.attempted_on = None
        try:
            self.saved = json.loads((self.data_dir / "history.json").read_text(encoding="utf-8"))
            if not isinstance(self.saved, dict) or not isinstance(self.saved.get("history"), list):
                raise ValueError("历史格式不正确")
        except FileNotFoundError:
            self.saved = {"history": []}
        except (ValueError, OSError) as error:
            # Preserve damaged files instead of silently overwriting the user's history.
            history_path = self.data_dir / "history.json"
            backup = history_path.with_name("history.backup-" + dt.datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
            history_path.replace(backup)
            self.saved = {"history": []}
            self.message = "阅读记录格式异常，已备份原文件。"

    def state(self):
        with self.lock:
            today = local_today()
            current = next((x for x in self.saved["history"] if x.get("recommended_on") == today), None)
            latest = self.saved["history"][0] if self.saved["history"] else None
            return {"today": today, "date_basis": "电脑本地日期", "status": self.status, "message": self.message,
                    "article": current, "latest": latest, "history": self.saved["history"], "warnings": self.warnings,
                    "sources": SOURCES, "source_status": self.source_status, "updated_at": self.updated_at}

    def start(self):
        with self.lock:
            if self.status == "loading":
                return
            self.status = "loading"
            self.attempted_on = local_today()
            self.message = "正在读取一手来源、核验发布日期与正文篇幅，通常需要 10–40 秒。"
        threading.Thread(target=self.refresh, daemon=True).start()

    def refresh(self):
        try:
            self._refresh()
        except Exception as error:
            with self.lock:
                self.status = "error"
                self.message = "更新失败，已保留历史记录。请稍后重试。"
                self.warnings.append(type(error).__name__ + ": " + str(error)[:180])

    def _refresh(self):
        today = dt.date.fromisoformat(local_today())
        candidates, warnings, statuses = [], [], []

        def read_source(source):
            return parse_feed(fetch(source["feed"]), source, today)

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {pool.submit(read_source, source): source for source in SOURCES}
            for future in concurrent.futures.as_completed(jobs):
                source = jobs[future]
                try:
                    articles = future.result()
                    candidates.extend(articles)
                    statuses.append({"id": source["id"], "ok": True, "count": len(articles)})
                except Exception as error:
                    warnings.append(source["name"] + " 暂不可用：" + str(error)[:140])
                    statuses.append({"id": source["id"], "ok": False, "count": 0})

        with self.lock:
            self.warnings = warnings
            self.source_status = statuses
            self.updated_at = now_iso()
            # The same day's recommendation stays stable, even when refreshing feeds.
            if any(x.get("recommended_on") == today.isoformat() for x in self.saved["history"]):
                self.status = "ready"
                self.message = "来源已刷新；今天的推荐已保存，明天首次打开会重新选文。"
                return
            seen = {x["url"] for x in self.saved["history"]}

        unique = {a["url"]: a for a in candidates if a["url"] not in seen}
        ranked = sorted(unique.values(), key=lambda x: x["score"], reverse=True)
        selected = None
        # Prefer <=30 days. Only use 31–90 days when no verified short recent article works.
        for group in ([a for a in ranked if a["age_days"] <= 30], [a for a in ranked if a["age_days"] > 30]):
            for offset in range(0, min(len(group), 24), 6):
                verified = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                    jobs = {pool.submit(inspect_article, article): article for article in group[offset:offset + 6]}
                    for future in concurrent.futures.as_completed(jobs):
                        try:
                            verified.append(future.result())
                        except Exception:
                            # Skip inaccessible or too-long articles; never invent a summary.
                            pass
                if verified:
                    selected = max(verified, key=lambda x: x["score"])
                    break
            if selected:
                break

        with self.lock:
            if selected:
                selected["recommended_on"] = today.isoformat()
                selected["read"] = False
                selected["why"] = f"发布于 {selected['published']}，与 {selected['topics'][0]} 相关；已打开原文，提取正文估算约 {selected['reading_minutes']} 分钟。来源为{selected['kind']}。"
                if selected["age_days"] > 30:
                    selected["why"] += "近 30 天未找到符合条件且未推荐过的短文，因此回退至近 90 天；这不是今日新闻。"
                # Write first so a failed save cannot masquerade as a persisted recommendation.
                updated = {"history": [selected] + self.saved["history"]}
                atomic_json(self.data_dir / "history.json", updated)
                self.saved = updated
                self.status = "ready"
                self.message = "今天的阅读已准备好。原文以英文为主，下方提供中文学习提示。"
            else:
                self.status = "empty"
                self.message = "本次未找到近 90 天内、未推荐过且预计 15 分钟以内的 Agent 技术文章。请稍后重试；历史文章仍可阅读。"

    def mark_read(self, url, read):
        with self.lock:
            updated = json.loads(json.dumps(self.saved))
            for item in updated["history"]:
                if item["url"] == url:
                    item["read"] = bool(read)
                    atomic_json(self.data_dir / "history.json", updated)
                    self.saved = updated
                    return True
        return False


def serve(reader, port=0, open_browser=True):
    token = secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, payload, status=200, content_type="application/json; charset=utf-8"):
            body = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def allowed_host(self):
            return self.headers.get("Host") == "127.0.0.1:" + str(self.server.server_port)

        def do_GET(self):
            if not self.allowed_host():
                return self.respond({"error": "Host not allowed"}, 403)
            if self.path == "/":
                return self.respond((ROOT / "ui.html").read_text(encoding="utf-8").replace("__TOKEN__", token), content_type="text/html; charset=utf-8")
            if self.path == "/api/state":
                # A page left open past midnight also gets its next daily recommendation.
                state = reader.state()
                if not state["article"] and state["status"] != "loading" and reader.attempted_on != local_today():
                    reader.start()
                    state = reader.state()
                return self.respond(state)
            return self.respond({"error": "Not found"}, 404)

        def do_POST(self):
            if not self.allowed_host() or self.headers.get("X-Reader-Token") != token:
                return self.respond({"error": "Forbidden"}, 403)
            if self.path == "/api/refresh":
                reader.start()
                return self.respond({"ok": True})
            if self.path == "/api/read":
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 4096:
                        raise ValueError("Invalid body length")
                    body = json.loads(self.rfile.read(length))
                    if not isinstance(body, dict) or not isinstance(body.get("read"), bool):
                        raise ValueError("Invalid request")
                    result = reader.mark_read(body.get("url"), body["read"])
                    return self.respond({"ok": result}, 200 if result else 404)
                except (ValueError, TypeError):
                    return self.respond({"error": "Invalid request"}, 400)
            return self.respond({"error": "Not found"}, 404)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{server.server_port}"
    print("Agent Daily:", url, flush=True)
    print("Close this terminal to stop. No API key required.", flush=True)
    if not reader.state()["article"]:
        reader.start()
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description="每日一篇 AI Agent 技术文章")
    parser.add_argument("--refresh", action="store_true", help="仅更新并退出，不启动网页")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    reader = Reader(args.data_dir)
    if args.refresh:
        reader.refresh()
        print(json.dumps(reader.state(), ensure_ascii=True, indent=2))
        return 0 if reader.state()["article"] else 1
    serve(reader, args.port, not args.no_browser)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
