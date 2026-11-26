#!/bin/bash
set -e

echo "=== Установка Almaty Healthcare (Frappe 16) ==="
read -p "Введите домен клиники (например, clinic.kz): " SITE_NAME
read -s -p "Придумайте пароль Administrator для сайта: " ADMIN_PASS
echo ""
read -s -p "Придумайте root-пароль от MariaDB (базы данных): " DB_ROOT_PASS
echo ""
read -p "Введите GitHub логин (Info0987654321): " GIT_USER
read -s -p "Введите GitHub Personal Access Token (ghp_...): " GIT_TOKEN
echo ""

cd ~/frappe-bench

# 1. Скачиваем ERPNext и Healthcare (если еще не скачаны в bench)
if [ ! -d "apps/erpnext" ]; then
    bench get-app erpnext --branch version-16
fi

if [ ! -d "apps/healthcare" ]; then
    bench get-app healthcare --branch version-16
fi

# 2. Скачиваем или обновляем ваше приложение из приватного GitHub
REPO_URL="https://${GIT_USER}:${GIT_TOKEN}@://github.com"
if [ ! -d "apps/almatyhealthcare" ]; then
    bench get-app "$REPO_URL" --branch version-16
else
    cd ~/frappe-bench/apps/almatyhealthcare
    git pull origin version-16
    cd ~/frappe-bench
fi

# 3. Создаем сайт и ставим приложения
bench new-site "$SITE_NAME" --db-root-password "$DB_ROOT_PASS" --admin-password "$ADMIN_PASS"
bench --site "$SITE_NAME" install-app erpnext
bench --site "$SITE_NAME" install-app healthcare
bench --site "$SITE_NAME" install-app almatyhealthcare

# 4. Настраиваем домен, планировщик и SSL
bench config dns_multitenant on
bench setup nginx --yes
sudo service nginx reload
sudo -H $(which bench) setup lets-encrypt "$SITE_NAME"
bench --site "$SITE_NAME" enable-scheduler

bench --site "$SITE_NAME" execute almatyhealthcare.seed_loader.load_all
echo "============================================================"
echo "Готово! Откройте https://$SITE_NAME и пройдите Setup Wizard."
echo "После мастера настройки выполните: bench --site $SITE_NAME migrate"
bench --site "$SITE_NAME" execute almatyhealthcare.seed_loader.load_all
echo "============================================================"
