# 开发与测试

## 环境与预览

- Python 3.11+：抓取、生成、预览与 Python 测试，只用标准库。
- Node.js 22+ 与 npm：仅用于前端测试、Playwright 浏览器测试和 Prettier 格式整理。
- Git：同步仓库。刷新文章需要访问四个来源，自动测试不依赖外部文章服务。

Windows 执行 `py -3 preview.py`，macOS／Linux 执行 `python3 preview.py`。关闭终端即停止预览。手机不能访问另一台电脑的 `127.0.0.1`，公网使用请先部署。

## 生成内容

```powershell
py -3 build.py --utc-offset 8
```

只用已有历史重建、不联网：

```powershell
py -3 build.py --no-refresh
```

默认保留同日已有推荐。无合适文章保留历史；全部来源不可达或更新器异常会非零退出，发布任务因此失败，线上已有版本保留。

## 测试与格式

```powershell
py -3 -m unittest discover -s tests -v
npm ci
npm test
npx playwright install chromium webkit
npm run test:browser
npm run format:check
```

macOS／Linux 用 `python3` 替换 `py -3`。Linux 缺少系统库时，使用官方命令 `npx playwright install --with-deps chromium webkit`。浏览器测试自动启动本机 HTTP 服务。

- Python：来源、日期、机构署名、篇幅、重复推荐、失败恢复、公开导出。
- Node：数据模型、跨天、转义、本机状态和离线缓存逻辑。
- Playwright：Android 风格 Chromium 和 iPhone 风格 WebKit 下的真实交互、离线重开、导入导出、历史导读、网络失败和排版溢出。

`npm run format` 整理前端、测试、工作流和文档。不要手动编辑 `site/bootstrap.js`，它由生成器输出。

## 发布与维护

PR 的 Checks 工作流测试，无部署或写入权限。`main` 推送、手动或每日定时发布均先执行测试，再联网构建、保存历史、发布 Pages。失败的浏览器 trace 在 Actions 诊断附件中。

`data/history.json` 仅保存公开文章信息。个人状态在 localStorage。新增字段时同步更新 `PUBLIC_FIELDS`、前端校验与测试。

来源在 `reader_core.py`。新增来源时同步维护 Python 白名单和 `site/model.js` 原文链接白名单，确保 RSS 署名与原文域名一致。关键词筛选不等于事实核查。

修改 cron 与 `build.py --utc-offset` 要保持一致，cron 始终使用 UTC。
