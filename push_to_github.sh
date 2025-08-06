#!/bin/bash

echo "=== GitHub 推送助手 ==="
echo ""
echo "请输入您的 GitHub 用户名："
read username

echo ""
echo "选择连接方式："
echo "1) HTTPS (推荐新手)"
echo "2) SSH (需要配置 SSH key)"
read -p "请选择 (1 或 2): " connection_type

if [ "$connection_type" == "1" ]; then
    remote_url="https://github.com/$username/OndoFinance.git"
else
    remote_url="git@github.com:$username/OndoFinance.git"
fi

echo ""
echo "正在添加远程仓库..."
git remote add origin $remote_url 2>/dev/null || {
    echo "远程仓库已存在，正在更新..."
    git remote set-url origin $remote_url
}

echo "正在设置主分支..."
git branch -M main

echo ""
echo "正在推送到 GitHub..."
echo "如果是 HTTPS 方式，可能需要输入您的 GitHub 用户名和密码/token"
git push -u origin main

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 成功推送到 GitHub！"
    echo ""
    echo "您的项目现在可以在以下地址访问："
    echo "https://github.com/$username/OndoFinance"
else
    echo ""
    echo "❌ 推送失败，可能的原因："
    echo "1. 您还没有在 GitHub 上创建 OndoFinance 仓库"
    echo "2. 用户名或密码错误"
    echo "3. 如果使用 HTTPS，您可能需要使用 Personal Access Token 而不是密码"
    echo ""
    echo "请先在 GitHub 上创建仓库，然后重试。"
    echo "详细步骤请查看 GitHub_Setup_Guide.md"
fi