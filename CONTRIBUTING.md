# 贡献指南

感谢你考虑为星穹叙事弧做贡献！

## 开发流程

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/你的特性`
3. 提交更改：`git commit -m '添加xxx功能'`
4. 推送到分支：`git push origin feature/你的特性`
5. 提交 Pull Request

## 环境要求

- Python 3.11+
- Node.js 20+
- Docker & Docker Compose（可选，推荐）

## 代码规范

### Python
- 遵循 PEP 8
- 类型注解：所有函数参数和返回值必须有类型标注
- 异步优先：I/O 操作使用 async/await
- 文档字符串：公共函数/类必须有 docstring

### TypeScript / React
- 遵循 ESLint + Prettier 配置
- 使用 TypeScript 严格模式
- 组件文件使用 PascalCase
- 自定义 Hooks 使用 use 前缀

## 提交信息格式

```
<类型>(<范围>): <简短描述>

[可选详细描述]
```

类型：`feat` / `fix` / `docs` / `style` / `refactor` / `test` / `chore`

示例：
```
feat(engine): 添加角色冲突检测仲裁模块
fix(api): 修复tick计数重置导致章节映射错误
docs: 更新API文档
```

## 测试

- Python：`pytest tests/`
- TypeScript：`npm test`
- 新功能应包含对应测试

## 问题反馈

- Bug 报告：请使用 GitHub Issues
- 功能建议：请使用 Discussions
- 安全问题：请直接联系维护者
