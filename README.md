# Gerador de Números da Mega-Sena

<p align="center">
  <img alt="GitHub top language" src="https://img.shields.io/github/languages/top/Bulletdev/SorteadorMegaSena?color=04D361&labelColor=000000">
  <a href="https://github.com/Bulletdev/SorteadorMegaSena/actions">
    <img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Bulletdev/SorteadorMegaSena/ci.yml?branch=main&color=04D361&labelColor=000000&label=CI">
  </a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-04D361?labelColor=000000">
  <img alt="License" src="https://img.shields.io/github/license/Bulletdev/SorteadorMegaSena?color=04D361&labelColor=000000">
  <a href="https://www.linkedin.com/in/Michael-Bullet/">
    <img alt="Made by" src="https://img.shields.io/static/v1?label=made%20by&message=Michael%20Bullet&color=04D361&labelColor=000000">
  </a>
</p>

<p align="center">
  <img alt="Mega da Virada" src="mega-da-virada.jpg" width="640">
</p>

Gerador de combinações para a Mega-Sena em Python, com interface gráfica, dashboard web e análise estatística sobre o histórico real de sorteios. Mais de 3000 concursos ficam empacotados no projeto e podem ser atualizados a partir da API pública de loterias.

## Sumário

- [Funcionalidades](#funcionalidades)
- [Estrutura](#estrutura)
- [Pré-requisitos](#pré-requisitos)
- [Instalação](#instalação)
- [Uso](#uso)
- [Métodos de geração](#métodos-de-geração)
- [Otimizações matemáticas](#otimizações-matemáticas)
- [Dados](#dados)
- [Testes](#testes)
- [Aviso legal](#aviso-legal)
- [Licença](#licença)

## Funcionalidades

- Seis estratégias de geração: mais frequentes, menos frequentes, atrasados, sorteio ponderado pela frequência, misto e aleatório.
- Análise estatística sobre o histórico real: frequência das dezenas, dezenas atrasadas, proporção par/ímpar, soma das dezenas e taxa de acúmulo.
- Interface gráfica (Tkinter) com abas de gerador e de estatísticas.
- Dashboard web interativo, que roda offline no navegador.
- Atualizador de dados a partir da API pública de loterias.
- Subpacote `ml/` de otimizações matemáticas fundamentadas e sem promessa de previsão: desdobramento com garantia, valor esperado, simulação e backtest walk-forward que mede as estratégias contra o histórico real.
- Núcleo desacoplado da interface, coberto por testes automatizados.

## Estrutura

```text
mega_sena/
  core.py       # geração e análise de combinações
  data.py       # carregamento e modelagem dos sorteios
  stats.py      # estatísticas sobre o histórico
  updater.py    # atualização dos dados via API pública
  gui.py        # interface gráfica (Tkinter)
  __main__.py   # python -m mega_sena
  ml/           # otimizações matemáticas (estudo honesto)
    simulate.py   # simulação de Monte Carlo e teste de colisão
    wheels.py     # desdobramento com garantia (covering design)
    ev.py         # valor esperado com divisão de prêmio e timing
    backtest.py   # avaliação walk-forward contra o histórico real
data/
  megasena_all.json     # histórico completo dos concursos
  mega_da_virada.json   # sorteios da Mega da Virada
  mega_da_virada.csv    # mesma base em CSV
web/
  index.html    # dashboard web interativo
tests/          # testes (pytest)
```

## Pré-requisitos

- Python 3.9 ou superior.
- Tkinter, necessário apenas para a interface gráfica. Normalmente já acompanha o Python, em algumas distribuições Linux é preciso instalar com `sudo apt install python3-tk`.

Nenhuma dependência externa é necessária para executar, o projeto usa apenas a biblioteca padrão.

## Instalação

```bash
git clone https://github.com/bulletdev/SorteadorMegaSena.git
cd SorteadorMegaSena

# ambiente virtual (opcional)
python -m venv venv
source venv/bin/activate   # no Windows: venv\Scripts\activate
```

## Uso

Interface gráfica:

```bash
python -m mega_sena
```

Dashboard web: abra `web/index.html` no navegador.

Uso do núcleo via código:

```python
from mega_sena import SorteadorMegaSena

gerador = SorteadorMegaSena()                       # carrega o histórico real
jogos = gerador.generate_combinations("weighted", 5)
print(jogos)
```

Atualização dos dados a partir da API pública:

```bash
python -m mega_sena.updater            # baixa o histórico completo
python -m mega_sena.updater --latest   # mostra apenas o último concurso
```

Atualização do painel de bolões do dashboard, a partir de um dump consolidado da página de bolões das Loterias Caixa:

```bash
python -m mega_sena.boloes caminho/do/bolao_dump_clean.json
```

## Métodos de geração

| Método | Descrição |
| --- | --- |
| `most_frequent` | Dezenas historicamente mais sorteadas. |
| `least_frequent` | Dezenas historicamente menos sorteadas. |
| `overdue` | Dezenas mais atrasadas, há mais tempo sem sair. |
| `weighted` | Sorteio aleatório ponderado pela frequência histórica. |
| `mixed` | Combinação de dezenas frequentes e menos frequentes. |
| `random` | Geração totalmente aleatória. |

## Otimizações matemáticas

O subpacote `mega_sena/ml/` reúne otimizações matematicamente fundamentadas, com enquadramento honesto: num sorteio equiprovável nenhuma delas altera a probabilidade de acertar a sena, que é sempre 1 em 50.063.860, elas atuam apenas em reduzir o rateio, garantir faixas secundárias de forma condicional e informar o timing da aposta.

| Módulo | O que faz | O que não faz |
| --- | --- | --- |
| `ml.wheels` | Desdobramento com garantia via covering design, com economia frente ao jogo múltiplo fechado. | Não aumenta a chance da sena, a garantia é condicional a acertar dezenas dentro do pool. |
| `ml.ev` | Valor esperado com divisão de prêmio (Poisson), ponto de equilíbrio e índice de acúmulo. | Não diz quais números jogar, apenas quando o prêmio compensa o custo. |
| `ml.simulate` | Simulação de Monte Carlo e teste de colisão (paradoxo do aniversário). | Não prevê resultados. |
| `ml.backtest` | Avaliação walk-forward das estratégias contra o histórico real, usando os dados como evidência. | Não encontra estratégia vencedora, mostra com números que nenhuma supera o acaso. |

No núcleo entram ainda a `score_anti_divisao`, que estima quão impopular é um jogo para reduzir co-ganhadores, e o teste qui-quadrado em `stats.chi_square_uniformity`, que audita a uniformidade do sorteio.

```bash
python -m mega_sena.ml.wheels --pool "1 7 13 19 25 31 37 43" --garantia 4
python -m mega_sena.ml.ev --premio 200000000 --custo 6 --apostas 100000000
python -m mega_sena.ml.backtest --janela 500
python -m mega_sena.ml.backtest --evidencia
```

O backtest é a peça central do rigor do projeto, ele roda cada estratégia sobre o histórico real, gera cada aposta somente com os dados anteriores a cada sorteio e compara o desempenho ao baseline aleatório, o resultado reproduzível é que nenhuma estratégia baseada em frequência ou atraso supera o acaso, exatamente como a teoria prevê.

## Dados

O histórico fica em `data/megasena_all.json`, no mesmo formato da API comunitária de loterias da Caixa. O atualizador baixa a base completa, recorta os sorteios da Mega da Virada e regenera o dataset usado pelo dashboard.

## Testes

```bash
pip install -r requirements-dev.txt
pytest -q
```

A suíte cobre o núcleo de geração, as estatísticas, o carregamento de dados e as otimizações matemáticas, incluindo o backtest. O lint usa flake8 e pylint, executados também no CI em Python 3.9 a 3.12.

## Aviso legal

Projeto para fins educacionais e de entretenimento. A geração de números não aumenta as chances de ganhar, as probabilidades são as mesmas para qualquer combinação válida. Jogue com responsabilidade.

## Licença

Distribuído sob a licença MIT, veja [LICENSE](LICENSE).
