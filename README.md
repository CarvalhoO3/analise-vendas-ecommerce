# Vendas de um marketplace brasileiro: o que levar para a reunião comercial

*[English version](README.en.md)*

A pergunta que abre a pauta: quanto menor é a nota do cliente nos pedidos que chegam atrasados?

Nos 89.672 pedidos da Olist entregues no prazo, a nota média foi 4,28. Nos 2.860 que chegaram com 8 dias ou mais de atraso, foi 1,69. São **2,59 pontos a menos, com intervalo de 95% de 2,54 a 2,63** (teste de Welch, p menor que 0,001), e as notas 1 ou 2 passam de 9,5% para 79,4% dos pedidos.

Antes de levar esse número para a mesa, uma ressalva que mudou a forma como eu o apresento: em 2.783 desses 2.860 pedidos, o cliente respondeu a pesquisa antes de receber o produto. Na faixa de 8 dias ou mais sobram só 77 pedidos respondidos depois da entrega, poucos para uma comparação firme, então a comparação com o produto em mãos fica na faixa de 1 a 7 dias de atraso: contando só quem respondeu depois de receber, a nota fica 0,56 ponto abaixo da de quem recebeu no prazo (intervalo de 0,50 a 0,63). A conta completa está em [Quão firme é o número](#quão-firme-é-o-número).

Base: 97.905 pedidos reais e anonimizados da Olist, de jan/17 a ago/18, publicados no Kaggle. O [painel interativo](https://carvalhoo3.github.io/analise-vendas-ecommerce/painel.html) traz os mesmos números, com filtro de período, busca de categorias, nota dia a dia de atraso e mapa dos estados.

![Painel de Power BI](powerbi/imagens/painel-powerbi.png)

## A página que eu entregaria ao gestor

Imaginei o pedido de um gestor comercial: "o que os dados de venda dizem sobre o nosso período?". Estes são os cinco pontos, na ordem em que eu falaria:

<!-- CONCLUSOES:INICIO -->
1. Crescimento: o 1º semestre de 2018 faturou R$ 5,6 mi, 177,9% maior que o 1º semestre de 2017 (R$ 2,0 mi). O melhor mês foi nov/17 (mês da Black Friday), com R$ 1,0 mi.
2. Ticket médio: cada pedido custou em média R$ 160,19 ao cliente, e o frete representa 14,2% desse valor.
3. Categorias: a líder é Beleza saude, com 9,3% do faturamento. As 3 maiores somam 25,9%.
4. Atraso e nota: pedidos que chegaram no prazo têm nota média 4,28; com 8 dias ou mais de atraso, 1,69. As notas 1 ou 2 sobem de 9,5% para 79,4%. 6,8% dos pedidos entregues e avaliados chegaram atrasados. A queda de 2,59 pontos tem intervalo de 95% de 2,54 a 2,63 (p menor que 0,001), e comparando pedidos do mesmo estado ela continua em 2,01 pontos para qualquer atraso. Cuidado: em 2.783 dos 2.860 pedidos com 8 dias ou mais, o cliente respondeu a pesquisa antes de o produto chegar. Na faixa de 1 a 7 dias, entre quem respondeu já com o produto em mãos, a nota fica 0,56 ponto abaixo da de quem recebeu no prazo (intervalo de 0,50 a 0,63).
5. Concentração e recompra: SP responde por 41,9% dos pedidos e SP, RJ, MG somam 66,5%. Só 3,0% dos 94.707 clientes compraram mais de uma vez.
<!-- CONCLUSOES:FIM -->

Se a reunião só tivesse tempo para um ponto, eu levaria o 4. O atraso atinge poucos pedidos (6,8%), mas vem acompanhado de nota baixa, e a nota já é menor no primeiro dia: 3,73 com 1 dia de atraso e 2,68 com 3 dias ([`resultados/07_atraso_por_dia.csv`](resultados/07_atraso_por_dia.csv)).

O `analise.py` escreve essa lista a partir das consultas e guarda uma cópia em [`resultados/conclusoes.md`](resultados/conclusoes.md); os valores soltos ficam em [`resultados/numeros.json`](resultados/numeros.json).

## Quão firme é o número

| Comparação da nota média | Diferença | Intervalo de 95% |
|---|---|---|
| 8 dias ou mais de atraso contra no prazo | 2,59 pontos a menos | 2,54 a 2,63 |
| Qualquer atraso (1 dia ou mais) contra no prazo | 2,02 pontos a menos | 1,99 a 2,06 |
| Qualquer atraso, comparando dentro do mesmo estado | 2,01 pontos a menos | não calculei |
| 1 a 7 dias de atraso, só quem respondeu a pesquisa depois de receber | 0,56 ponto a menos | 0,50 a 0,63 |

A fatia de notas 1 ou 2 vai de 9,5% (intervalo de Wilson de 9,3% a 9,7%) no prazo para 79,4% (77,8% a 80,8%) com 8 dias ou mais. Tudo isso está em [`resultados/estatistica_atraso.csv`](resultados/estatistica_atraso.csv).

Três perguntas que eu me fiz antes de confiar na diferença:

A diferença pode ser acaso? Com milhares de pedidos em cada grupo, uso o teste de Welch para diferença de médias com a aproximação normal. O p-valor fica abaixo de 0,001 em todas as comparações da tabela.

Pode ser a geografia? Estados com mais atraso (21,5% dos pedidos em AL contra 4,5% em SP, em [`resultados/08_atraso_mesmo_estado.csv`](resultados/08_atraso_mesmo_estado.csv)) poderiam ter nota menor por outros motivos. Por isso comparei cada estado com ele mesmo e tirei a média das diferenças, com peso pelo número de pedidos atrasados. Deu 2,01 pontos, quase igual aos 2,02 da comparação geral, e a nota caiu em 26 dos 27 estados. A exceção é o AP, com 2 pedidos atrasados.

O cliente respondeu com o produto em mãos? Segundo a descrição da base no Kaggle, a Olist envia a pesquisa quando o pedido chega ou quando vence a data prometida. No dicionário da base, `review_creation_date` é o dia em que a pesquisa foi enviada e `review_answer_timestamp` é o momento da resposta. A consulta [`09_atraso_teste.sql`](sql/09_atraso_teste.sql) compara o momento da resposta com o momento da entrega, com horário: em 2.783 dos 2.860 pedidos com 8 dias ou mais, o cliente respondeu antes de o produto chegar, e na faixa de 1 a 7 dias isso vale para 49,6% deles. A nota de 1,69 mede, portanto, a experiência de quem ainda esperava. Na faixa de 1 a 7 dias sobram 1.850 pedidos respondidos depois da entrega, com nota média 3,72 contra 4,28 de quem recebeu no prazo e também respondeu depois de receber. Esses 0,56 ponto comparam um subgrupo separado pela data da resposta, sem sorteio. Quem responde depois da entrega pode ser diferente de quem responde antes, então o número vale para esse subgrupo.

## A consulta por trás da comparação por estado

São 9 consultas comentadas em [`sql/`](sql/), rodadas pelo `analise.py` num banco SQLite. Esta é a que compara pedidos do mesmo estado. A CTE `por_estado` resume cada estado em uma linha, e duas funções de janela trabalham em cima dela: `SUM(...) OVER ()` dá o peso de cada estado entre os atrasados e `RANK() OVER (...)` ordena os estados pela taxa de atraso.

```sql
WITH nota_por_pedido AS (
    SELECT order_id, AVG(review_score) AS nota
    FROM reviews
    GROUP BY order_id
),
entregas AS (
    SELECT o.order_id, c.customer_state AS estado,
           julianday(date(o.order_delivered_customer_date))
             - julianday(date(o.order_estimated_delivery_date)) AS dias_atraso
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status = 'delivered' -- e o mesmo período das outras consultas
),
por_estado AS (
    SELECT e.estado,
           SUM(CASE WHEN e.dias_atraso <= 0 THEN 1 ELSE 0 END) AS pedidos_no_prazo,
           SUM(CASE WHEN e.dias_atraso >  0 THEN 1 ELSE 0 END) AS pedidos_atrasados,
           AVG(CASE WHEN e.dias_atraso <= 0 THEN n.nota END)   AS nota_no_prazo,
           AVG(CASE WHEN e.dias_atraso >  0 THEN n.nota END)   AS nota_atrasados
    FROM entregas e
    JOIN nota_por_pedido n ON n.order_id = e.order_id
    GROUP BY e.estado
)
SELECT estado, pedidos_no_prazo, pedidos_atrasados,
       ROUND(nota_atrasados - nota_no_prazo, 4)                            AS diferenca,
       ROUND(100.0 * pedidos_atrasados / SUM(pedidos_atrasados) OVER (), 2) AS peso_pct,
       RANK() OVER (ORDER BY pedidos_atrasados * 1.0
                    / (pedidos_no_prazo + pedidos_atrasados) DESC)         AS posicao_em_atraso
FROM por_estado
ORDER BY pedidos_atrasados DESC;
```

O arquivo completo é o [`08_atraso_mesmo_estado.sql`](sql/08_atraso_mesmo_estado.sql). A curva dia a dia ([`07_atraso_por_dia.sql`](sql/07_atraso_por_dia.sql)) usa `LAG` para mostrar quanto a nota perde a cada dia a mais de atraso.

| Consulta | Responde |
|---|---|
| `01_faturamento_mensal.sql` | faturamento e pedidos por mês |
| `02_ticket_medio.sql` | ticket médio, com e sem frete |
| `03_top_categorias.sql` | faturamento de todas as categorias |
| `04_atraso_x_avaliacao.sql` | nota por faixa de atraso |
| `05_estados.sql` | pedidos e ticket dos 27 estados |
| `06_recompra.sql` | clientes com mais de um pedido |
| `07_atraso_por_dia.sql` | nota para cada dia de atraso, de 0 a 21 ou mais |
| `08_atraso_mesmo_estado.sql` | atraso contra nota dentro de cada estado |
| `09_atraso_teste.sql` | tamanho, média e variância de cada grupo, e quem respondeu a pesquisa antes da entrega |

## Decisões que tomei

Fiquei com jan/2017 a ago/2018 porque são os meses completos: 2016 tem pouquíssimos pedidos e set/out de 2018 aparecem cortados na base. Pedidos cancelados ou indisponíveis ficam de fora.

Alguns pedidos têm mais de uma avaliação. Tirei a média por pedido antes de qualquer comparação, para nenhum pedido contar duas vezes. Pelo mesmo motivo somo os itens de cada pedido antes do ticket médio. Para a recompra, conto pelo `customer_unique_id`: na base, cada pedido ganha um código de cliente novo, e contar por esse código esconderia quem voltou.

Escolhi 8 dias como corte da faixa mais longa porque a curva dia a dia mostra a nota parada perto de 1,7 a partir daí. As três faixas são uma simplificação para a reunião; o painel mostra os 22 pontos da curva.

Para o teste estatístico, escrevi as contas (Welch e intervalo de Wilson) em poucas linhas de Python, a partir de contagens, médias e variâncias que o SQL entrega. Evitei trazer o SciPy só para isso.

O que não deu certo, duas vezes. A primeira versão deste relatório, já publicada, apresentava os 4,28 contra 1,69 como o efeito do atraso na satisfação com a compra. Na segunda, cruzei a data da avaliação com a data da entrega e escrevi que 2.859 dos 2.860 clientes da faixa mais longa avaliaram antes de receber. Só que a coluna que usei, `review_creation_date`, é o dia em que a pesquisa foi enviada. Como a Olist envia a pesquisa na data prometida quando o pedido atrasa, aquele número saía quase automático e não provava nada sobre a resposta. Refiz a conta com `review_answer_timestamp`, o momento da resposta, comparado ao momento da entrega. A ressalva continua de pé (2.783 dos 2.860 responderam antes de receber), e a diferença entre quem respondeu com o produto em mãos foi de 0,77 para 0,56 ponto. Mantive o 1,69, porque ele mede algo real (a reação de quem está esperando), e deixei ao lado a comparação só com quem respondeu depois de receber.

## O que estes números não dizem

- A nota vai de 1 a 5 e é uma escala de ordem. Tratar a média como número contínuo é uma simplificação comum, que funciona para comparar grupos grandes e perde detalhe nos pequenos.
- Atraso e nota baixa andam juntos, mas a base não diz o motivo de cada nota. Um pedido atrasado pode ter chegado também com defeito, e as comparações aqui não isolam isso.
- O crescimento de 177,9% parte do começo da operação: jan/17 teve 787 pedidos e jan/18, 7.187 ([`resultados/01_faturamento_mensal.csv`](resultados/01_faturamento_mensal.csv)). Parte da alta pode ser a própria plataforma crescendo, e esta base não separa isso.
- Faturamento e ticket medem coisas diferentes. O faturamento soma o preço dos itens, sem frete (R$ 13,4 mi); o ticket médio de R$ 160,19 é o que o cliente pagou, frete incluído.
- A recompra de 3,0% vale para uma janela de 20 meses. Quem comprou pela primeira vez em ago/18 teve pouco tempo para voltar.
- 1,3% do faturamento vem de produtos sem categoria na base. Eles aparecem como `sem_categoria` em [`resultados/03_top_categorias.csv`](resultados/03_top_categorias.csv) para não sumirem da conta.

## Próximos passos

Se este relatório virasse trabalho de verdade, eu testaria um modelo de regressão ordinal com atraso, estado, categoria, valor do frete e o momento da resposta juntos, porque a comparação por estado controla só o estado e a comparação de quem respondeu depois da entrega usa um subgrupo separado pela data. Também quero ver se quem deu nota baixa por atraso comprou menos de novo, mas a recompra de 3,0% deixa pouca gente para comparar. Por último, levaria as estatísticas desta seção para o Power BI, que hoje mostra só as médias.

## Versão em Power BI

A pasta [`powerbi/`](powerbi/) tem o mesmo estudo salvo como projeto do Power BI (formato PBIP), em que modelo e relatório viram arquivos de texto. Dá para ler as medidas DAX no próprio GitHub, em [`fato_pedidos.tmdl`](powerbi/VendasOlist.SemanticModel/definition/tables/fato_pedidos.tmdl): Faturamento, Pedidos, Ticket Médio, % Frete, Nota Média, % Notas 1 ou 2, % Entregas Atrasadas, Clientes e % Recompra.

O modelo é uma estrela com `fato_pedidos` (um pedido por linha), `fato_itens` (um item por linha, com a categoria), `dim_calendario` (datas em DAX) e `dim_estado` (estado e região). O [`powerbi/preparar_tabelas.py`](powerbi/preparar_tabelas.py) monta essas tabelas com as mesmas regras das consultas SQL, e o Power Query lê os CSVs de `powerbi/dados/`, troca campo vazio por nulo e define os tipos.

Conferi o Power BI contra o SQL: 97.905 pedidos, R$ 13,4 mi, ticket de R$ 160,19, nota 4,28 no prazo contra 1,69 com 8 dias ou mais de atraso e 6,8% de entregas atrasadas. Só a contagem de clientes fica um pouco menor no Power BI, porque o modelo deixa de fora clientes cujos pedidos não têm itens.

Para abrir, instale o Power BI Desktop (gratuito), abra `powerbi/VendasOlist.pbip` e clique em Atualizar. Os dados vêm deste repositório no GitHub; para usar arquivos locais, vá em *Transformar dados > Editar parâmetros* e troque `PastaDados` pelo caminho da pasta `powerbi\dados\` (com a barra no fim).

## Rodar de novo

Precisa de Python 3.9 ou mais novo, com pandas, matplotlib e Pillow (`python -m pip install pandas matplotlib pillow`). Baixe os CSVs para `dados/` (PowerShell, dentro da pasta do projeto):

```powershell
mkdir dados
$base = "https://raw.githubusercontent.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist/master/files"
foreach ($f in "olist_orders_dataset.csv","olist_order_items_dataset.csv","olist_customers_dataset.csv","olist_products_dataset.csv","olist_order_reviews_dataset.csv") {
  curl.exe -L -o "dados\$f" "$base/$f"
}
```

Quem preferir a fonte oficial pode baixar o zip no Kaggle e pôr esses 5 arquivos em `dados/`. Depois rode `python -I analise.py` (sem o `-I` se o Python não achar o pandas). Isso refaz `graficos/`, `resultados/` e `painel.html`.

## Fonte e licenças

Dados: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), publicado pela Olist no Kaggle sob a licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): uso com crédito, sem fins comerciais e com a mesma licença em obras derivadas. São pedidos reais e anonimizados de 2016 a 2018. Baixei os CSVs de uma cópia idêntica no GitHub, [spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist](https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist), e usei cinco tabelas: pedidos, itens, clientes, produtos e avaliações. Os CSVs brutos ficam fora do Git.

Os arquivos derivados da base que estão no repositório (`resultados/`, `powerbi/dados/` e os gráficos) seguem a mesma CC BY-NC-SA 4.0. O código (SQL, Python, HTML e o projeto do Power BI) está sob a licença [MIT](LICENSE).

Ferramentas: SQL (SQLite), Python, pandas, matplotlib, Power BI (Power Query, DAX, modelo estrela), HTML, CSS e JavaScript.
