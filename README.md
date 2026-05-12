# personal-toolbox

自己开发的本地工具集合仓库。

每个工具放在 `tools/` 下独立维护。后续如果有多个工具复用的脚本、模板或库，可以放到 `shared/`、`scripts/` 或 `docs/`。

## Tools

### Mercari Assistant

路径：`tools/mercari-assistant`

面向日本 Mercari 个人账号的本地辅助上架工具。当前已包含：

- 照片扫描和按时间分组
- contact sheet 生成
- ChatGPT 网页辅助提示词生成
- 本地审核页面
- 审核状态和人工修改保存
- 审核通过商品导出
- OpenAI / DeepSeek / Mercari 浏览器自动化预留接口

详见 [tools/mercari-assistant/README.md](tools/mercari-assistant/README.md)。

## Repository Layout

```text
personal-toolbox/
  tools/
    mercari-assistant/
  shared/
  docs/
  scripts/
```
