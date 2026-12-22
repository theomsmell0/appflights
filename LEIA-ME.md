# Monitor de passagens internacionais

A cada 30 minutos procura voos baratos do Brasil para o exterior e avisa no celular. Voos nacionais, pacotes, hotéis e ofertas só em milhas são ignorados.

## 1. Receber no celular

1. Instale o app **ntfy** (Android ou iPhone).
2. Toque em **+** e assine o tópico que está em `ntfy_topic`, no arquivo `segredos.json`.
3. Teste com `python monitor.py --teste`.

Não divulgue o tópico: quem souber o nome consegue ler e enviar avisos.

## 2. Ligar a busca direta de preços (recomendado)

Sem isto, o monitor só acompanha sites de promoção. Crie uma conta grátis em travelpayouts.com, copie o token da API e cole em `travelpayouts_token`, no `segredos.json`. Depois rode `python monitor.py --simular` para conferir.

Os preços vêm de buscas recentes de outros usuários, então podem ter mudado. Confira antes de comprar.

## 3. Rodar 24/7

**GitHub Actions (funciona com o PC desligado)**

1. Crie um repositório **privado** no GitHub e envie esta pasta. O `segredos.json` fica de fora.
2. Em *Settings > Secrets and variables > Actions*, crie `NTFY_TOPIC` e `TRAVELPAYOUTS_TOKEN`.
3. Em *Actions*, abra "Monitor de passagens" e clique em *Run workflow* para testar.

O GitHub pode atrasar alguns minutos os horários agendados. São cerca de 1.440 minutos por mês, abaixo da cota grátis de 2.000 para repositórios privados.

**Neste PC (só com ele ligado):** `powershell -ExecutionPolicy Bypass -File instalar_windows.ps1`

## Ajustes (`config.json`)

- `teto_ida_e_volta`: preço máximo por região, em reais. Diminua para receber menos avisos.
- `origens`: cidades de saída usadas na busca direta (código IATA). Hoje São Paulo (`SAO`) e Belém (`BEL`), com avisos separados e identificados. Nos sites de promoção, títulos que citam só outra cidade de saída são ignorados; essa regra fica em `OUTRA_SAIDA` e `SAIDA_ACEITA`, no `monitor.py`.
- `repetir_se_cair_pct`: só avisa de novo sobre um destino se o preço cair pelo menos isso, ou depois de `repetir_apos_dias`.
