Projeto desenvolvido em Python para consumo, tratamento e visualização
de dados públicos por meio de APIs externas. O projeto foi baseado no
desafio de criar aplicações utilizando dados reais, autenticação
opcional, paginação, estruturas JSON e visualizações interativas.

O repositório está organizado em três níveis: - **Nível 2 -- APIs
externas:** consumo de APIs para busca e análise de livros, análise de
sentimentos e comparação de estatísticas de jogadores da NBA. - **Nível
3 -- Dados estruturados:** cruzamento de datasets de fontes distintas
(clima x agricultura, compras públicas, indicadores econômicos). -
**Nível 4 -- Integrações avançadas:** dados em tempo real, autenticação
opcional e dashboards interativos (Câmara, OpenSky e NASA).

## Funcionalidades

## Nível 2

### \| Sistema de Busca e Análise de Livros

Localizado em
[`nivel2/nivel2_livros/busca_livros.py`](./nivel2/nivel2_livros/busca_livros.py).

Utiliza a API Google Books para: - Buscar livros a partir de termos
informados pelo usuário; - Consultar informações bibliográficas, como
título, autores, editora, data de publicação e categorias; - Organizar e
tratar os resultados utilizando Pandas; - Exportar os resultados da
pesquisa para arquivos CSV; - Identificar e listar os 10 livros mais
antigos encontrados; - Gerar gráficos com a distribuição de livros por
ano de publicação e por gênero; - Salvar os resultados e as
visualizações na pasta de saídas do Nível 2.

### \| Conversor de Emoções e Análise de Sentimentos

Localizado em
[`nivel2/nivel2_sentimentos/conversor_emocoes.py`](./nivel2/nivel2_sentimentos/conversor_emocoes.py).

Utiliza a API de inferência do Hugging Face e a biblioteca TextBlob como
alternativa local para: - Receber textos informados pelo usuário; -
Analisar sentimentos e classificar os resultados como positivos,
negativos ou neutros; - Processar múltiplos textos em uma mesma
execução; - Utilizar um modelo multilíngue de análise de sentimentos,
adequado para textos em português; - Utilizar o TextBlob como
alternativa local quando a análise pela API não estiver disponível; -
Gerar arquivos CSV com os resultados da análise; - Criar gráficos para
visualizar a distribuição dos sentimentos identificados; - Utilizar a
biblioteca pyttsx3 para converter textos em áudio localmente; - Salvar
os áudios gerados no formato WAV na pasta de saídas do Nível 2.

### \| Comparação de Estatísticas de Jogadores da NBA

Localizado em
[`nivel2/nivel2_esportes/estatisticas_nba.py`](./nivel2/nivel2_esportes/estatisticas_nba.py).

Utiliza a API-Sports Basketball para: - Consultar estatísticas de
jogadores da NBA; - Buscar informações de equipes e jogadores; -
Comparar dois jogadores informados pelo usuário; - Consultar dados de
uma temporada selecionada; - Analisar indicadores como pontos, rebotes e
assistências; - Organizar as estatísticas em tabelas utilizando
Pandas; - Gerar arquivos CSV com as estatísticas individuais e o ranking
dos jogadores; - Criar um gráfico comparativo entre os jogadores
pesquisados; - Utilizar autenticação por chave de API; - Aplicar
intervalos entre requisições para respeitar os limites de acesso da API.

### \| Monitor de Indicadores Agropecuários e Climáticos

Localizado em
[`nivel3/nivel3_agro/monitor_agro_clima.py`](./nivel3/nivel3_agro/monitor_agro_clima.py).

Utiliza a API de agregados do IBGE (Pesquisa Agrícola Municipal) e o Open-Meteo para: 
- Buscar produção, área colhida e rendimento de uma cultura por UF; 
- Buscar precipitação e temperatura históricas por UF; 
- Gerar um gráfico comparativo entre precipitação acumulada e produção, com correlação; 
- Gerar um mapa de calor da produtividade média por UF, com a chuva sobreposta; 
- Trabalhar com séries temporais, datas e dados geoespaciais (malha de UFs do IBGE).

### \| Painel de Compras Públicas Federais

Localizado em
[`nivel3/nivel3_compras/painel_compras.py`](./nivel3/nivel3_compras/painel_compras.py).

Utiliza a API de Dados Abertos do Compras.gov.br para: 
- Consultar contratações e resultados de itens com paginação; 
- Gerar um mapa de calor (Folium) com o valor homologado por UF; 
- Criar o ranking dos 10 fornecedores com maior valor em um período, com filtro por ramo de
negócio (classe do catálogo); 
- Criar o ranking de órgãos e a evolução mensal dos valores; 
- Consultar fornecedores do SICAF por UF (amostra); 
- Utilizar cache local para reduzir requisições repetidas.

### \| Dashboard de Indicadores Econômicos Brasileiros

Localizado em
[`nivel3/nivel3_economia/dashboard_economia.py`](./nivel3/nivel3_economia/dashboard_economia.py).

Utiliza o Banco Central (SGS) e o IPEADATA (OData) para: 
- Buscar até 5 indicadores de fontes distintas simultaneamente; 
- Harmonizar séries de frequências diferentes (diária, mensal, trimestral, anual); 
- Gerar gráficos de linhas normalizados (base 100); 
- Calcular a correlação entre dois indicadores, com dispersão e linha de tendência; 
- Buscar séries do IPEADATA pelo nome.

## Nível 4

### \| Dashboard de Atividade Legislativa

Localizado em
[`nivel4/nivel4_camara/camara_legislativo.py`](./nivel4/nivel4_camara/camara_legislativo.py).

Utiliza a API de Dados Abertos da Câmara dos Deputados para: 
- Buscar proposições por tema e ano; 
- Criar um ranking dos deputados que mais apresentaram proposições; 
- Consultar votações do plenário; 
- Analisar a participação dos partidos ao longo dos meses; 
- Gerar gráficos de barras e heatmaps; 
- Trabalhar com paginação e dados JSON aninhados; 
- Utilizar cache local para reduzir requisições repetidas.

### \| Rastreador de Voos em Tempo Real

Localizado em
[`nivel4/nivel4_opensky/rastreador_voos.py`](./nivel4/nivel4_opensky/rastreador_voos.py).

Utiliza a OpenSky Network para: 
- Consultar aeronaves sobrevoando o Brasil; 
- Filtrar aeronaves por categoria; 
- Exibir posições em um mapa interativo; 
- Consultar a trajetória de uma aeronave pelo código ICAO24; 
- Gerar mapas utilizando a biblioteca Folium; 
- Utilizar autenticação opcional para a API.

### \| Dashboard de Exploração Espacial

Localizado em
[`nivel4/nivel4_nasa/painel_nasa.py`](./nivel4/nivel4_nasa/painel_nasa.py).

Utiliza APIs da NASA, da EONET e do Exoplanet Archive para: 
- Consultar asteroides próximos da Terra; 
- Comparar distância, velocidade e tamanho dos asteroides; 
- Exibir a imagem astronômica do dia; 
- Analisar exoplanetas por método de descoberta; 
- Exibir eventos naturais recentes em um mapa; 
- Gerar um dashboard HTML com abas interativas.

## Tecnologias utilizadas

-   Python
-   Requests
-   Pandas
-   Matplotlib
-   Seaborn
-   Plotly
-   Folium
-   Python-dotenv
-   TextBlob
-   pyttsx3

## Estrutura do projeto

    ed-ams1-apis-externas/
    ├── nivel2/
    │   ├── nivel2_livros/       busca_livros.py
    │   ├── nivel2_sentimentos/  conversor_emocoes.py
    │   ├── nivel2_esportes/     estatisticas_nba.py
    │   └── saidas/              CSVs, gráficos e áudios gerados
    ├── nivel3/
    │   ├── nivel3_agro/         monitor_agro_clima.py
    │   ├── nivel3_compras/      painel_compras.py
    │   ├── nivel3_economia/     dashboard_economia.py
    │   ├── saidas/              gráficos e mapas gerados
    │   └── .cache/              cache das requisições (não versionar)
    ├── nivel4/
    │   ├── nivel4_camara/       camara_legislativo.py
    │   ├── nivel4_opensky/      rastreador_voos.py
    │   ├── nivel4_nasa/         painel_nasa.py
    │   └── saidas/              gráficos e mapas gerados
    ├── .env.example
    ├── requirements.txt
    └── README.md

## Como baixar & visualizar o projeto

Clone o repositório utilizando o Git:

``` bash
git clone https://github.com/nanda-pereira/ed-ams1-apis-externas.git
cd ed-ams1-apis-externas
```

### Configurar o ambiente

Crie um ambiente virtual:

Windows

    python -m venv venv
    venv\Scripts\activate

Linux ou macOS

    python3 -m venv venv
    source venv/bin/activate

Instale as dependências:

    pip install -r requirements.txt

### Configuração das APIs

**Nível 2:** configure as chaves necessárias no arquivo `.env`, criado a
partir do `.env.example`.

Para o Google Books, utilize uma chave da API Google Books. A
disponibilidade de consultas pode depender das cotas configuradas no
projeto Google Cloud.

Para a análise de sentimentos, a variável `HF_TOKEN` pode ser utilizada
para autenticação na API do Hugging Face. O modelo padrão configurado é
`cardiffnlp/twitter-xlm-roberta-base-sentiment`. O programa também
possui uma alternativa local com TextBlob.

Para as estatísticas da NBA, utilize uma chave da API-Sports Basketball
na variável `API_SPORTS_KEY`. O plano gratuito possui limites de
requisições e de temporadas disponíveis.

As variáveis utilizadas nos projetos do Nível 2 são:

    GOOGLE_BOOKS_API_KEY=sua_chave_do_google_books
    HF_TOKEN=seu_token_do_hugging_face
    HF_SENTIMENT_MODEL=cardiffnlp/twitter-xlm-roberta-base-sentiment
    API_SPORTS_KEY=sua_chave_da_api_sports

**Nível 3:** nenhuma configuração é necessária. IBGE, Open-Meteo,
Compras.gov.br, Banco Central e IPEADATA são abertas e não exigem chave.

**Nível 4:** renomeie o arquivo `.env.example` para somente `.env`,
removendo o `.example`. Edite o arquivo `.env` adicionando as suas
chaves obtidas nos sites, substituindo os campos:

    NASA_API_KEY=sua_chave_da_nasa
    OPENSKY_CLIENT_ID=seu_client_id_opcional
    OPENSKY_CLIENT_SECRET=seu_client_secret_opcional

A API da NASA pode ser utilizada com uma chave gratuita obtida em:
https://api.nasa.gov/ A OpenSky pode ser utilizada sem autenticação para
consultas básicas. As credenciais são opcionais e permitem limites de
acesso maiores.

Nunca compartilhe ou versione o arquivo `.env` com suas chaves reais.

## Como executar

Execute os comandos a partir da raiz do repositório, com o ambiente
virtual ativado. Cada programa abre um menu interativo no terminal ou
solicita informações conforme o exercício.

## Nível 2

### \| Busca e Análise de Livros

    python nivel2/nivel2_livros/busca_livros.py

O programa permite: 
- Informar termos para pesquisar livros; 
- Consultar e organizar os metadados retornados pela API; 
- Exportar os livros encontrados para CSV; 
- Listar os 10 livros mais antigos encontrados; 
- Gerar gráficos por ano de publicação e por gênero.

Os arquivos gerados serão salvos em: `nivel2/saidas/`

Arquivos de saída: - `livros_busca.csv` - `10_livros_mais_antigos.csv` -
`livros_por_ano.png` - `livros_por_genero.png`

### \| Conversor de Emoções

    python nivel2/nivel2_sentimentos/conversor_emocoes.py

O programa permite: 
- Informar textos para análise de sentimentos; 
- Classificar os textos como positivos, negativos ou neutros; 
- Processar vários textos na mesma execução; 
- Utilizar a API do Hugging Face ou a alternativa local TextBlob; 
- Converter textos em áudio utilizando a biblioteca pyttsx3.

Para finalizar a entrada de textos, pressione Enter em uma linha vazia.

Os arquivos gerados serão salvos em: `nivel2/saidas/`

Os resultados incluem um arquivo CSV, um gráfico de distribuição dos
sentimentos e arquivos de áudio no formato WAV.

### \| Estatísticas da NBA

    python nivel2/nivel2_esportes/estatisticas_nba.py

O programa permite: 
- Informar os nomes de dois jogadores; 
- Selecionar a temporada desejada; 
- Consultar e comparar as estatísticas disponíveis; 
- Gerar tabelas e um gráfico comparativo.

Os arquivos gerados serão salvos em: `nivel2/saidas/`

Arquivos de saída: - `estatisticas_jogadores_nba.csv` -
`ranking_jogadores_nba.csv` - `comparacao_jogadores_nba.png`

A API-Sports possui limites de requisições. No plano gratuito utilizado
durante o desenvolvimento, a disponibilidade de temporadas é limitada e
as consultas podem levar alguns minutos devido aos intervalos
necessários entre as requisições.

## Nível 3

### \| Monitor Agro-Climático

    python nivel3/nivel3_agro/monitor_agro_clima.py

O programa permite escolher entre: 
- Gráfico de precipitação x produção (solicita UF, cultura, número de anos e, opcionalmente, os meses da safra); 
- Mapa de calor da produtividade média por UF (solicita a cultura e o número de anos).

### \| Painel de Compras Públicas

    python nivel3/nivel3_compras/painel_compras.py

O programa permite escolher entre: 
- Mapa de calor do valor homologado por UF; 
- Ranking dos 10 maiores fornecedores, com filtro opcional por ramo de negócio;
- Ranking de órgãos e evolução mensal;
- Fornecedores do SICAF por UF.

O programa solicita o período (padrão: últimos 90 dias) e o limite de
páginas por consulta. Períodos longos geram muitas requisições; o cache
local evita repeti-las.

### \| Indicadores Econômicos

    python nivel3/nivel3_economia/dashboard_economia.py

O programa permite escolher entre: 
- Comparar até 5 indicadores em um gráfico normalizado (base 100); 
- Calcular a correlação entre 2 indicadores; 
- Buscar séries no IPEADATA pelo nome.
Os gráficos e mapas gerados serão salvos em: `nivel3/saidas/`

## Nível 4

### \| Câmara dos Deputados

    python nivel4/nivel4_camara/camara_legislativo.py

O programa solicitará: 
- O tema da pesquisa; 
- O ano desejado. 
Ao final, os gráficos e arquivos gerados serão salvos em: `nivel4/saidas/`

### \| Rastreador de Voos - OpenSky

    python nivel4/nivel4_opensky/rastreador_voos.py

O programa permite escolher entre: 
- Visualizar aeronaves sobrevoando o Brasil; 
- Consultar a trajetória de uma aeronave utilizando o ICAO24. 
Os mapas são gerados em formato HTML dentro da pasta: `nivel4/saidas/`

### \| NASA

    python nivel4/nivel4_nasa/painel_nasa.py

O programa permite escolher entre: 
- Gerar um gráfico sobre asteroides próximos da Terra; 
- Criar um dashboard com APOD, exoplanetas e eventos naturais. 
Os resultados são salvos em: `nivel4/saidas/`

## Objetivos do projeto

Este projeto foi desenvolvido para praticar: 
- Consumo de APIs REST; 
- Autenticação opcional; 
- Paginação de dados; 
- Tratamento de JSON aninhado; 
- Organização e análise de dados com Pandas; 
- Análise de sentimentos com modelos de linguagem; 
- Processamento de textos e conversão de texto em áudio; 
- Busca e tratamento de metadados bibliográficos; 
- Comparação de estatísticas esportivas; 
- Séries temporais, normalização e correlação entre datasets distintos; 
- Criação de gráficos estatísticos; 
- Criação de mapas interativos; 
- Geração de dashboards em HTML; 
- Uso de dados públicos reais para análise.

## Fontes dos dados

### Nível 2

-   [Google Books API](https://developers.google.com/books)
-   [Hugging Face Inference
    API](https://huggingface.co/docs/api-inference/index)
-   [Modelo de análise de sentimentos
    CardiffNLP](https://huggingface.co/cardiffnlp/twitter-xlm-roberta-base-sentiment)
-   [TextBlob](https://textblob.readthedocs.io/)
-   [API-Sports
    Basketball](https://www.api-sports.io/documentation/basketball/v1)

### Nível 3

-   [IBGE - API de Dados Agregados
    (SIDRA)](https://servicodados.ibge.gov.br/api/docs/agregados)
-   [IBGE - API de Malhas
    Geográficas](https://servicodados.ibge.gov.br/api/docs/malhas)
-   [Open-Meteo - Historical Weather
    API](https://open-meteo.com/en/docs/historical-weather-api)
-   [API de Dados Abertos do
    Compras.gov.br](https://dadosabertos.compras.gov.br/swagger-ui/index.html)
-   [Banco Central - Sistema Gerenciador de Séries Temporais
    (SGS)](https://dadosabertos.bcb.gov.br/)
-   [IPEADATA](http://www.ipeadata.gov.br/)

### Nível 4

-   [API de Dados Abertos da Câmara dos
    Deputados](https://dadosabertos.camara.leg.br/)
-   [OpenSky Network](https://opensky-network.org/)
-   [NASA Open APIs](https://api.nasa.gov/)
-   [NASA EONET](https://eonet.gsfc.nasa.gov/)
-   [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/)