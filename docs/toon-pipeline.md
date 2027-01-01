# Formato TOON (padrao a partir de 01/01/2027): desenho animado narrado pela Zapi

Decisao do usuario: TODO video B da rotina passa a ser TOON (cenarios animados, Zapi grande narrando, titulos em adesivo; sem cards/quadros/barras). Os estilos hud/forja (tools/gen.py) ficam so como fallback.

## Receita (por video, ~2-4 min de render)
1. Roteiro .md (roteiros/AAAA-MM-DD_tema.md) e config JSON (copie configs/piloto-mascote.json; kind "list"). Campos usados pelo TOON: hook_lines [texto, cor, tamanho], hook_box, items[{title, badge, why, rating 1-5, col}], cta_title [2 linhas], cta_boxes [[texto,cor] x3], wav (trilha lofi), out. Opcionais: mascot_lines (falas do balao do gancho), mascot_cta. 7 itens, ate ~16 caracteres por titulo de 1 linha (2 linhas OK).
2. Trilha: `mkdir -p /home/claude/reel/music/mSEED && cd /home/claude/reel/music/mSEED && python3 /home/claude/nakama-zap-videos/tools/lofi.py SEED 24`; aponte "wav" para o lofi_nakama.wav.
3. Fontes (ambiente novo): baixar Dela.ttf e Bangers.ttf para /home/claude/reel/fonts/ (raw.githubusercontent.com/google/fonts, ofl/delagothicone/DelaGothicOne-Regular.ttf e ofl/bangers/Bangers-Regular.ttf).
4. NARRACAO (ElevenLabs, ferramentas mcp__ElevenLabs__): carregue via ToolSearch (creative_create_flow, creative_generate_speech, creative_get_flow_run_status). Voz fixa: Celina, voice_id oOGHmureaquK8vYEBdgu, model_id eleven_v4, generations_count 1, um flow_id para todas. 9 falas (custo ~65-100 creditos cada):
   - cena 0 (gancho): "[excited] Sete animes de <tema> pra comecar! O ultimo e epico!" (maximo ~4,5 s)
   - cenas 1-7: "Numero um: <TITULO>! <frase de 'why'>." ... (o ultimo: "[excited] Numero sete, o mais epico: <TITULO>! <why>.")
   - cena 8 (CTA): "[cheerful] Qual <tema> voce comeca? Comenta, salva e segue pra parte dois!"
   Chame em poucas por vez (3 por bloco) para evitar "Free generations are busy"; se uma falhar com esse erro, NAO repita no mesmo turno: veja a regra de fallback abaixo. Poll com creative_get_flow_run_status ate completed; salve o resultado em arquivo e baixe cada audio com curl usando o `fallback_download_url` (o download_url costuma ser bloqueado pelo proxy) para /home/claude/reel/voice/sceneK.mp3 (K = cena 0..8). Nao gere a mesma fala duas vezes.
5. `python3 tools/narrar.py <config> /home/claude/reel/voice /home/claude/reel/voice/narracao.wav` (posiciona cada fala; veja se a CTA nao estoura os 71 s).
6. Render em 2 metades em paralelo: `python3 tools/toon.py <config> /home/claude/reel/out/part0.mp4 <narracao.wav> 0/2` e `... part1.mp4 ... 1/2` (tools/mascot.py e a Zapi, importada pelo toon.py).
7. `python3 tools/toon_finish.py <config> /home/claude/reel/out <narracao.wav> videos/AAAA-MM-DD_tema_zaptaku.mp4` (junta, musica + SFX + voz). Confira ffprobe (65-75 s, audio) e alguns quadros com Read. Commit/push e agende como sempre (raw.githubusercontent.com).

## Fallback (nunca publicar video com cena muda)
Se qualquer fala falhar (ElevenLabs ocupado, sem creditos, erro), faca esse dia no estilo antigo (tools/gen.py hud/forja, sem voz) ou com o jeito A, e avise no relatorio e na PushNotification. Antes de gerar, se possivel confira o saldo com creditos disponiveis (agents/account usage); o lote de 3 videos custa ~1.900 creditos de voz.

## Regras que continuam
Sem personagens/trechos/imagens de terceiros (a Zapi e original), sem "nakama", sem spoilers, ~71 s, gancho + 7 itens + CTA, opiniao/nota propria, marca @zaptaku.
