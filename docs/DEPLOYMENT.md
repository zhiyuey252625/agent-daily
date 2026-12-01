# 免费部署自己的版本

使用公开 GitHub 仓库、GitHub Pages 和标准 GitHub Actions，不需要 API Key、付费域名或单独购买服务器。平台免费额度和政策以 GitHub 当时规则为准。

## 推荐：Fork 已有项目

1. 登录自己的 GitHub 账号，打开 [本项目](https://github.com/zhiyuey252625/agent-daily)。
2. 点击右上角 **Fork → Create a new fork**，保留默认的 `main` 分支，仓库名可以继续用 `agent-daily`。
3. 在自己的仓库打开 **Actions**，如有提示，启用工作流。Fork 的定时任务通常需要手动启用。
4. 打开 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。首次发布前必须完成这一步。
5. 回到 **Actions → Update and publish Agent Daily → Run workflow → main → Run workflow**。
6. 等待检查、生成与发布全部成功。在任务的 `github-pages` 部署链接或 Settings → Pages 查看真实网址，通常为 `https://你的用户名.github.io/你的仓库名/`。
7. 手机浏览器打开网址，确认同步成功，再添加到主屏幕。源代码页面不是手机阅读入口。

Fork 会保留公开文章历史，后续从尚未生成的日期开始选文，不需要清空历史。Fork 不会带走别人在手机上的收藏和已读。

## ZIP 上传到新空仓库

1. 本仓库 **Code → Download ZIP**，完整解压。
2. 创建一个公开的空仓库，不勾选 README、License 或 .gitignore。
3. Windows 安装 Git 和 Python 3.11+ 后，双击 `publish.cmd`，填写仓库 HTTPS 地址、提交者昵称和邮箱。邮箱会公开，可使用 GitHub Settings → Emails 提供的 noreply 邮箱。
4. 如需登录，在 Git 弹出的官方页面完成，不要把密码、验证码或 token 填进项目文件。
5. 上传完成后执行上方第 4–7 步。

`publish.cmd` 仅适合未初始化 Git 的 ZIP 副本。克隆或 Fork 的项目直接使用 Git，不要重复运行上传助手。助手不会强制推送；中途失败先保存报错，按故障文档排查。

## 定时任务与权限

默认每天 UTC 00:10 执行，对应北京时间 08:10。GitHub 调度可能延迟，不是准时通知服务。公开仓库长期无活动时可能停用定时任务，需到 Actions 重新启用。

发布工作流已声明写入公开历史和 Pages 部署所需权限。组织政策、分支保护或受限令牌仍可能阻止写入，按实际报错处理，不要公开个人 token。

## 更新与迁移

Fork 用户可用 GitHub 的 **Sync fork → Update branch** 获取代码更新。自行修改的文件可能产生冲突，先备份和检查差异。若双方都修改过文章历史，不要盲目覆盖，按日期去重并保留所需记录。

更换托管服务时部署整个 `site/` 到 HTTPS 静态站点即可，保留相对路径。继续每日更新还需安排 Python 执行 `build.py` 并重新发布生成文件；仅上传一次 HTML 不会自动选文。
