@echo off
REM Abre o app Prospera BPO Financeiro. Feche esta janela para desligar o app.
cd /d "%~dp0"
title Prospera BPO Financeiro
echo Abrindo o Prospera BPO Financeiro no navegador...
echo Nao feche esta janela enquanto estiver usando o app.
python -m streamlit run streamlit_app.py
if errorlevel 1 pause
