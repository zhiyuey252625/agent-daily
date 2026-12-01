# Agent Daily 手机版

每天一篇 AI Agent 技术文章，配中文概念导读、阅读问题和小练习。手机浏览器可用，发布到 HTTPS 后可添加到主屏幕。无需手机安装 Python，也无需 API Key。

**本交付包尚未发布到公网，没有可用的公网网址。** 下面是准备好的免费发布流程。你尚未注册账号，因此仍需自己完成 GitHub 注册和登录。不会代你注册、购买域名或收费服务。

## 先体验页面

在 Windows 电脑上双击 `preview.cmd`。它会启动仅本机可访问的预览并打开浏览器，调整窗口宽度可看手机版排版。这个预览地址不能在另一台手机上打开，也不是公网网址。

包内已有来自一手来源、经过实际抓取的首篇推荐。它始终显示真实的发布日期和推荐日期；预览包不会自动冒充今天的新文章。

## 免费上线：GitHub Pages + GitHub Actions

建议仓库名用 `agent-daily`。免费方案使用 GitHub 公开仓库和 GitHub 提供的子域名，无需购买服务器或域名。公开仓库的标准 GitHub Actions 执行器通常免费；以你注册时的平台规则为准。本方案不使用任何收费 API，不需要启用付费服务。

1. 在 [GitHub 注册](https://github.com/signup)，自行完成邮箱验证与登录。
2. 在 [创建仓库](https://github.com/new) 页面，名称填 `agent-daily`，选择 **Public**。**不要勾选 README、.gitignore 或 License**，创建空仓库。
3. 在电脑上完整解压发布包。双击 `publish.cmd`，按提示粘贴新仓库的 HTTPS 地址，填写提交者昵称和邮箱。邮箱会作为公开提交信息；可以在 [GitHub 邮箱设置](https://github.com/settings/emails) 复制 GitHub 提供的 noreply 邮箱。Git 可能打开浏览器要求登录，请在官方页面自行完成。程序不会读取密码或 token。
4. 上传后，在仓库打开 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。
5. 打开 **Actions → Update and publish Agent Daily → Run workflow → Run workflow**。如果看到启用 Actions 的提示，先启用本仓库的 Actions。首次上传自动触发的任务可能因为第 4 步尚未完成而失败；完成设置后手动运行一次即可。
6. 等待任务变绿。**Settings → Pages** 或成功任务的部署项会显示实际网址。项目站点通常类似 `https://你的用户名.github.io/agent-daily/`，以平台显示的真实地址为准。
7. 手机浏览器打开实际网址。iPhone 用 Safari 的“分享 → 添加到主屏幕”；Android 在 Chrome / Edge 菜单选择“安装应用”或“添加到主屏幕”。微信等内置浏览器可能需要先选择“在浏览器中打开”。

**建议先用公共网址验证内容能正常加载，再添加到主屏幕。** 初次在线打开并完成缓存后，切换飞行模式，再从主屏幕打开，可检查你的手机浏览器是否支持离线阅读。安装能力因浏览器而异，iOS 没有统一的自动安装按钮。

### 每天如何更新

- GitHub Actions 在 **中国标准时间每天 08:10（UTC 00:10）尝试执行**。推荐日期按 UTC+8 计算，电脑可以关机。平台定时任务可能延迟，不是准时推送服务。
- 没有设置系统通知或每日提醒。手机打开时自动检查网站内容，页面可见时每 5 分钟检查；“检查更新”只读取最新发布结果，不会让服务器额外抓一篇文章。
- 每个日期只保留一篇，同篇不重复。优先近 30 天文章，确有不足才回退至近 90 天，明确标注。无合适文章就保留旧记录，不凑数。
- 来源为 OpenAI、Hugging Face、Google Research、Microsoft Research。原文多为英文。中文部分是学习提示，不是逐篇翻译、模型摘要或独立事实核查。
- 只保留最近 180 篇供网页阅读；生成器仍保留完整公开推荐历史，以避免重复。
- **GitHub 可能在公开仓库连续 60 天没有活动后停用定时工作流**。如果停更，检查 Actions 任务是否被停用、网络来源报错、仓库权限或 Pages 设置。可手动运行任务。
- 如果 GitHub 提示工作流无写入权限，检查 **Settings → Actions → General → Workflow permissions** 是否允许仓库的工作流按配置写入公开推荐数据。组织政策限制或分支保护也可能阻止自动提交。

### 手机离线与隐私

- 页面、概念导读、学习问题、短摘录和已有文章列表会在手机本地缓存。**不缓存原文全文**；打开外部原文需要联网。
- 收藏、已读和字号只存在手机浏览器，不写入公开仓库，也不发送到服务器。清除网站数据、更换域名或使用无痕模式可能丢失记录；“来源与设置”可导出／导入备份。
- PWA 离线缓存要求 HTTPS（本机 localhost 预览除外）。不是下载一个 HTML 文件就能每天自动更新。
- 手机能访问外部网络有助于访问 GitHub Pages 与原文；平台或来源故障仍可能影响更新。没有网络时会显示缓存和原推荐日期，不显示虚假的“今日更新”。

## 无法上传时

- 提示没有 Git：先安装 [Git for Windows](https://git-scm.com/download/win)，重新打开程序。
- `Authentication failed`：需要在 Git 弹出的官方登录页面完成认证；不要向本程序提供 token。
- 非空仓库或上传中途失败：程序不会强制推送。保留错误信息，从原始压缩包重新解压到新文件夹，使用一个新的空仓库重试。
- 如果网站 404：先确认 Pages 任务已经成功，并使用平台给出的完整地址（包含仓库名路径）。
- 注册或登录需要验证码／安全验证：自行完成，不需要把验证码告诉别人。

## 目录与技术说明

```text
site/                    手机上访问的全部静态网页，可迁移到任何 HTTPS 静态托管
data/history.json        公开的文章推荐历史，不含你的个人阅读状态
reader_core.py           来源抓取、日期过滤、正文提取、选文
build.py                 生成 daily.json、首屏数据和图标
.github/workflows/       每日生成并发布网页的任务
publish.cmd              Windows 首次上传入口
preview.cmd              电脑本地预览入口
tests/                   数据边界与内容生成检查
```

程序只用 Python 标准库，前端不依赖外部 CDN。你也可以将 `site/` 部署到现有的 HTTPS 静态托管；要继续每日更新，需要同时运行 `py -3 build.py`（Linux 使用 `python build.py`）并重新发布生成后的目录。

运行自检：

```powershell
py -3 -m unittest discover -s tests -v
node --test tests/model.test.cjs tests/app.test.cjs
```

如果想调整时区：修改工作流 cron 和 `build.py --utc-offset` 参数，保持两者一致。当前 UTC+8 来自你提到的中国网络使用场景；手机设置页会显示这个日期基准。
