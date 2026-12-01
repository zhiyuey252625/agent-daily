"""User-run first publication helper. Authentication is handled by Git itself."""
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("Agent Daily 手机版 · 首次上传到你的 GitHub 仓库")
    print("先在 github.com 创建一个公开的空仓库，不勾选 README、License 或 .gitignore。")
    print("将上传本文件夹中的程序和公开文章记录。手机上的收藏、已读记录不会上传。")
    git = shutil.which("git")
    if not git:
        print("未找到 Git，请先安装 https://git-scm.com/download/win")
        return 1
    repo = input("粘贴新建仓库的 HTTPS 地址：https://github.com/用户名/仓库名\n> ").strip().rstrip("/")
    match = re.fullmatch(r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?", repo)
    if not match:
        print("地址格式不正确；仅接受 github.com 的 HTTPS 仓库地址。")
        return 1
    owner, repository = match.groups()
    if owner.startswith("-") or repository in {".", ".."} or repository.startswith("-"):
        print("仓库地址无效。")
        return 1
    if (ROOT / ".git").exists():
        print("此文件夹已初始化过 Git。为避免覆盖已有仓库，请重新解压原始发布包后重试。")
        print("若先前已经上传成功，直接到 GitHub 的 Settings → Pages 配置即可。")
        return 1
    name = input("Git 提交者昵称（可以与 GitHub 用户名相同）：\n> ").strip()
    email = input("Git 提交者邮箱（会公开；可复制 GitHub Settings → Emails 中的 noreply 邮箱）：\n> ").strip()
    if not name or not email or "@" not in email or any(c in name+email for c in "\r\n\x00"):
        print("请填写有效昵称与邮箱。")
        return 1
    print("接下来 Git 可能打开浏览器，请在官方 GitHub 页面完成登录。请勿把密码或 token 粘贴到本程序。")
    commands = [
        ["init", "-b", "main"],
        ["config", "user.name", name],
        ["config", "user.email", email],
        ["add", "."],
        ["commit", "-m", "Create Agent Daily mobile reader"],
        ["remote", "add", "origin", repo + ("" if repo.endswith(".git") else ".git")],
        ["push", "-u", "origin", "main"],
    ]
    try:
        for args in commands:
            subprocess.run([git, *args], cwd=ROOT, check=True)
    except subprocess.CalledProcessError:
        print("上传未完成，请查看上方 Git 的错误。不会强制推送或覆盖远程仓库。")
        return 1
    print("\n上传成功！现在到仓库 Settings → Pages → Source，选择 GitHub Actions。")
    print("然后打开 Actions → Update and publish Agent Daily → Run workflow → Run workflow。")
    print("发布任务变绿后，实际网址见该任务或 Settings → Pages。")
    print(f"项目仓库： https://github.com/{owner}/{repository}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
