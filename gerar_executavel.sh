#!/bin/bash

echo "============================================================"
echo "GERANDO EXECUTAVEL DO TESTADOR DE LINKS"
echo "============================================================"
echo ""

echo "[1/3] Instalando PyInstaller..."
pip install pyinstaller

echo ""
echo "[2/3] Gerando executavel..."
pyinstaller --onefile --console --name "TestadorDeLinks" link_tester.py

echo ""
echo "[3/3] Copiando arquivos necessarios..."
if [ -f "dist/TestadorDeLinks" ]; then
    cp "dist/TestadorDeLinks" "TestadorDeLinks"
    chmod +x "TestadorDeLinks"
    echo ""
    echo "============================================================"
    echo "✓ EXECUTAVEL GERADO COM SUCESSO!"
    echo "============================================================"
    echo ""
    echo "Arquivo criado: TestadorDeLinks"
    echo ""
    echo "COMO USAR:"
    echo "1. Coloque o arquivo links.txt na mesma pasta do executavel"
    echo "2. Execute ./TestadorDeLinks"
    echo "3. Aguarde o processamento"
    echo "4. Verifique o arquivo resultados_links.xlsx"
    echo ""
else
    echo ""
    echo "✗ ERRO ao gerar executavel!"
    echo ""
fi

echo ""
read -p "Pressione ENTER para continuar..."
