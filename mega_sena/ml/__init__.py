"""Subpacote de experimentos de ML/estatística sobre a Mega-Sena.

Estudo honesto da aleatoriedade e otimizações matemáticas reais:

- ``simulate``: simulação de Monte Carlo e teste de colisão (birthday paradox).
- ``wheels``: desdobramento com garantia determinística (covering design).
- ``ev``: valor esperado com divisão de prêmio e índice de acúmulo (timing).
- ``backtest``: avaliação walk-forward das estratégias contra o histórico real,
  usando os dados como evidência em vez de afirmação.

Nada aqui prevê números nem aumenta a chance de ganhar: as garantias são
condicionais e o EV trata apenas de quanto se leva, e quando, caso se ganhe.
"""
