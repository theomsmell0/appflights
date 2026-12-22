# Monitor de passagens internacionais

Procura passagens baratas de **São Paulo** e **Belém** para fora do Brasil, a cada 30 minutos, e avisa no celular quando encontra uma abaixo do preço máximo definido.

## Como funciona

1. **O GitHub Actions inicia o monitor** mais ou menos a cada 30 minutos, mesmo com o PC desligado.
2. **O monitor consulta as fontes:**
   - **Travelpayouts/Aviasales:** menores preços encontrados recentemente por outras pessoas, para cada cidade de saída.
   - **Sites de promoção:** Melhores Destinos, Passageiro de Primeira e Pontos pra Voar (posts dos últimos 7 dias).
3. **Filtra os resultados.** Ficam de fora:
   - voos nacionais e voos do exterior para o Brasil;
   - pacotes, hotéis, seguros e ofertas só em milhas;
   - promoções que citam apenas outra cidade de saída;
   - preços acima do teto da região.
4. **Envia os avisos** pelo app ntfy, no máximo 8 por rodada, começando pelas melhores ofertas. O restante fica para a rodada seguinte.
5. **Guarda o que já avisou** em `estado.json`, para não repetir.

### Quando um aviso se repete

- **Busca direta:** só se o preço cair pelo menos 10% ou depois de 14 dias. São Paulo e Belém são contadas separadamente.
- **Sites de promoção:** cada post gera um único aviso.

### Preço máximo, ida e volta

| Região | Teto |
|---|---|
| América do Sul | R$ 1.100 |
| Caribe | R$ 1.700 |
| América Central e México | R$ 2.000 |
| América do Norte | R$ 2.200 |
| Europa | R$ 3.150 |
| África | R$ 3.600 |
| Oriente Médio | R$ 4.300 |
| Ásia | R$ 5.000 |
| Oceania | R$ 6.500 |

Ofertas 20% ou mais abaixo do teto chegam com prioridade máxima. Quando um site anuncia só o valor do trecho, o monitor dobra o preço para comparar.

## Limitações

- Os preços da busca direta podem ter mudado. Confira antes de comprar.
- Promoções de sites sem cidade de saída no título também são avisadas, e podem não sair de São Paulo nem de Belém.
- O GitHub pode atrasar as execuções agendadas.

## Configuração

### Celular

1. Instale o app **ntfy** (Android ou iPhone) e permita as notificações.
2. Toque em **+** e assine o tópico cadastrado em `NTFY_TOPIC`.

Não divulgue o tópico: quem souber o nome consegue ler e enviar avisos.

### GitHub

Em *Settings > Secrets and variables > Actions*, cadastre:

| Segredo | Para que serve |
|---|---|
| `NTFY_TOPIC` | Canal que recebe os avisos. Obrigatório. |
| `TRAVELPAYOUTS_TOKEN` | Liga a busca direta de preços. Sem ele, só os sites de promoção são consultados. |

O uso estimado é de 1.440 minutos por mês, abaixo da cota grátis de 2.000 para repositórios privados.

## Acompanhar, desligar e religar

Na aba *Actions*, abra **Monitor de passagens**:

- **✓ verde:** rodou bem, mesmo sem nenhum aviso.
- **✗ vermelho:** houve erro. Abra a execução para ver a mensagem.
- **Rodar agora:** *Run workflow*.
- **Desligar ou religar:** menu **⋯**, *Disable workflow* ou *Enable workflow*.

Se uma fonte falhar 6 vezes seguidas, você recebe um aviso no celular.

## Ajustes

Edite o `config.json`:

| Campo | O que muda |
|---|---|
| `origens` | Cidades de saída da busca direta, em código IATA |
| `teto_ida_e_volta` | Preço máximo por região, em reais |
| `feeds` | Sites de promoção acompanhados |
| `idade_maxima_dias` | Idade máxima dos posts |
| `max_avisos_por_rodada` | Limite de avisos por rodada |
| `repetir_se_cair_pct` | Queda, em %, que gera novo aviso |
| `repetir_apos_dias` | Dias até poder repetir um destino |

Para os sites de promoção, a regra de cidade de saída fica em `OUTRA_SAIDA` e `SAIDA_ACEITA`, no `monitor.py`.

## Rodar no computador

Precisa só do Python 3.11 ou mais novo. Crie um `segredos.json`, que não é enviado ao GitHub:

```json
{"ntfy_topic": "seu-topico", "travelpayouts_token": "seu-token"}
```

```
python monitor.py --simular    # mostra o que avisaria, sem enviar
python monitor.py --teste      # envia uma notificação de teste
python monitor.py              # faz uma verificação
python monitor.py --loop 30    # verifica a cada 30 minutos
python -m unittest             # roda os testes
```

O `instalar_windows.ps1` agenda o monitor no Windows. Use apenas se não for usar o GitHub, para não receber avisos duplicados.

## Arquivos

| Arquivo | Função |
|---|---|
| `monitor.py` | O programa |
| `config.json` | Ajustes |
| `locais.json` | Cidades e aeroportos, para separar voos nacionais e internacionais |
| `estado.json` | Avisos já enviados, atualizado automaticamente |
| `test_monitor.py` | Testes |
| `.github/workflows/monitor.yml` | Agendamento no GitHub |
| `instalar_windows.ps1` | Agendamento opcional no Windows |
