# GitHub 项目设置指南

## 创建 GitHub 仓库

### 步骤 1：登录 GitHub
访问 [https://github.com](https://github.com) 并登录您的账户。

### 步骤 2：创建新仓库
1. 点击右上角的 **+** 图标
2. 选择 **New repository**
3. 填写仓库信息：
   - **Repository name**: `OndoFinance`
   - **Description**: `RWA tokenization platform technical development plan based on Ondo Finance model`
   - **Visibility**: 选择 `Public` 或 `Private`（根据您的需求）
   - **不要勾选** "Initialize this repository with a README"（因为我们已经有了）
4. 点击 **Create repository**

### 步骤 3：连接本地仓库到 GitHub

在创建仓库后，GitHub 会显示一些命令。在终端中运行以下命令：

```bash
# 添加远程仓库（请替换 YOUR_USERNAME 为您的 GitHub 用户名）
git remote add origin https://github.com/YOUR_USERNAME/OndoFinance.git

# 将主分支重命名为 main（如果需要）
git branch -M main

# 推送到 GitHub
git push -u origin main
```

如果您使用 SSH：
```bash
git remote add origin git@github.com:YOUR_USERNAME/OndoFinance.git
git branch -M main
git push -u origin main
```

## 项目说明

这个仓库包含了基于 Ondo Finance 模式的 RWA 代币化平台完整技术方案：

- 📋 **技术开发方案** - 详细的系统架构和实施计划
- 💻 **代码实现** - 智能合约和系统集成示例
- 📊 **业务策略** - 运营模式和财务预测
- 📑 **演示材料** - PPT 和文档资料

## 后续操作建议

### 1. 添加协作者（如果需要）
- 进入仓库设置 Settings → Manage access
- 点击 "Invite a collaborator"
- 输入协作者的 GitHub 用户名

### 2. 设置分支保护（推荐）
- 进入 Settings → Branches
- 添加规则保护 main 分支
- 要求 Pull Request 审查

### 3. 添加项目看板
- 点击 Projects 标签
- 创建新的项目看板来跟踪开发进度

### 4. 配置 Issues 模板
- 创建 `.github/ISSUE_TEMPLATE` 目录
- 添加 bug 报告和功能请求模板

### 5. 添加 License 文件
根据您的需求选择合适的开源协议：
- MIT License（宽松）
- Apache 2.0（专利保护）
- GPL v3（强制开源）

## 常用 Git 命令

```bash
# 查看状态
git status

# 添加更改
git add .

# 提交更改
git commit -m "您的提交信息"

# 推送到 GitHub
git push

# 拉取最新更改
git pull

# 创建新分支
git checkout -b feature/新功能名称

# 切换分支
git checkout main
```

## 需要帮助？

- GitHub 文档：https://docs.github.com
- Git 教程：https://git-scm.com/book/zh/v2

祝您项目顺利！🚀