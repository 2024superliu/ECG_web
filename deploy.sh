#!/bin/bash
# ECG自动诊断系统 - 一键部署脚本
# 用法: chmod +x deploy.sh && ./deploy.sh

set -e

echo "=========================================="
echo "  ECG自动诊断系统 - Docker部署"
echo "=========================================="

# 检查Docker
if ! command -v docker &> /dev/null; then
    echo "[错误] 未安装Docker，正在安装..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker $USER
    echo "[提示] Docker安装完成，请重新登录后再次运行此脚本"
    exit 1
fi

# 检查Docker Compose
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "[错误] 未安装Docker Compose，正在安装..."
    sudo apt-get update && sudo apt-get install -y docker-compose-plugin
fi

# 构建并启动
echo ""
echo "[1/3] 构建镜像..."
docker compose build

echo ""
echo "[2/3] 停止旧容器..."
docker compose down

echo ""
echo "[3/3] 启动服务..."
docker compose up -d

echo ""
echo "=========================================="
echo "  部署完成！"
echo ""
echo "  网站地址: http://$(hostname -I | awk '{print $1}')"
echo "  本地访问: http://localhost"
echo "  后端API:  http://localhost:8001"
echo "  API文档:  http://localhost:8001/docs"
echo ""
echo "  管理命令:"
echo "  查看日志: docker compose logs -f"
echo "  停止服务: docker compose down"
echo "  重启服务: docker compose restart"
echo "  更新部署: docker compose up -d --build"
echo "=========================================="
