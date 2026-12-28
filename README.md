# FAU1 0.1
Enviar ao GitHub (incluindo `.github`) → Actions → build → baixar o artefato FAU1.
Uso: deixe o jogo em modo janela, escolha o modo e clique em INICIAR. O FAU1 redimensiona a janela, amplia para a tela e restaura o tamanho ao parar (F10).
Limite: o cursor não é remapeado; em menus com mouse o clique pode ficar desalinhado.

## Estado real
- Modelo leve: rede própria, ~7,4 mil iterações em CPU, 8 texturas do three.js. SRGD NÃO usado (Hugging Face bloqueado).
- 5 imagens de exemplo do SRGD, x2: bicúbico 33,82 dB / 0,9221; FAU1 leve 33,96 dB / 0,9233 (ganho mínimo).
- Modelo "alta" (24 canais) ficou abaixo do bicúbico (33,03 dB) e não é distribuído.
- Não feito: temporal, HUD, 4 níveis de IA, escolha de saída, medidores de GPU/CPU/VRAM/RAM.
- App nunca executado em Windows. Tela cheia exclusiva não é suportada; só monitor principal.

## Treinar (GPU recomendada; retoma de models/*.pt)
pip install torch pillow onnx scikit-image
bash training/get_data.sh   # ou use o SRGD em training/data
python training/train.py --model alta --iters 200000
python training/evaluate.py PASTA_DE_PNG_HR

Texturas: verifique as licenças antes de redistribuir as imagens.
