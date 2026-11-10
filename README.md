Projeto desenvolvido em Python para consumo, tratamento e visualização de dados públicos por meio de APIs externas. O projeto foi baseado no desafio de criar aplicações utilizando dados reais, autenticação opcional, paginação, estruturas JSON e visualizações interativas.

O repositório está organizado em dois níveis:
- **Nível 3 – Dados estruturados:** cruzamento de datasets de fontes distintas (clima x agricultura, compras públicas, indicadores econômicos).
- **Nível 4 – Integrações avançadas:** dados em tempo real, autenticação opcional e dashboards interativos (Câmara, OpenSky e NASA).

## Funcionalidades

## Nível 3

### | Monitor de Indicadores Agropecuários e Climáticos
Localizado em [`nivel3/nivel3_agro/monitor_agro_clima.py`](./nivel3/nivel3_agro/monitor_agro_clima.py).

Utiliza a API de agregados do IBGE (Pesquisa Agrícola Municipal) e o Open-Meteo para:
- Buscar produção, área colhida e rendimento de uma cultura por UF;
- Buscar precipitação e temperatura históricas por UF;
- Gerar um gráfico comparativo entre precipitação acumulada e produção, com correlação;
- Gerar um mapa de calor da produtividade média por UF, com a chuva sobreposta;
- Trabalhar com séries temporais, datas e dados geoespaciais (malha de UFs do IBGE).

### | Painel de Compras Públicas Federais
Localizado em [`nivel3/nivel3_compras/painel_compras.py`](./nivel3/nivel3_compras/painel_compras.py).

Utiliza a API de Dados Abertos do Compras.gov.br para:
- Consultar contratações e resultados de itens com paginação;
- Gerar um mapa de calor (Folium) com o valor homologado por UF;
- Criar o ranking dos 10 fornecedores com maior valor em um período, com filtro por ramo de negócio (classe do catálogo);
- Criar o ranking de órgãos e a evolução mensal dos valores;
- Consultar fornecedores do SICAF por UF (amostra);
- Utilizar cache local para reduzir requisições repetidas.

### | Dashboard de Indicadores Econômicos Brasileiros
Localizado em [`nivel3/nivel3_economia/dashboard_economia.py`](./nivel3/nivel3_economia/dashboard_economia.py).

Utiliza o Banco Central (SGS) e o IPEADATA (OData) para:
- Buscar até 5 indicadores de fontes distintas simultaneamente;
- Harmonizar séries de frequências diferentes (diária, mensal, trimestral, anual);
- Gerar gráficos de linhas normalizados (base 100);
- Calcular a correlação entre dois indicadores, com dispersão e linha de tendência;
- Buscar séries do IPEADATA pelo nome.

## Nível 4

### | Dashboard de Atividade Legislativa
Localizado em [`nivel4/nivel4_camara/camara_legislativo.py`](./nivel4/nivel4_camara/camara_legislativo.py).

Utiliza a API de Dados Abertos da Câmara dos Deputados para:
- Buscar proposições por tema e ano;
- Criar um ranking dos deputados que mais apresentaram proposições;
- Consultar votações do plenário;
- Analisar a participação dos partidos ao longo dos meses;
- Gerar gráficos de barras e heatmaps;
- Trabalhar com paginação e dados JSON aninhados;
- Utilizar cache local para reduzir requisições repetidas.

### | Rastreador de Voos em Tempo Real
Localizado em [`nivel4/nivel4_opensky/rastreador_voos.py`](./nivel4/nivel4_opensky/rastreador_voos.py).

Utiliza a OpenSky Network para:
- Consultar aeronaves sobrevoando o Brasil;
- Filtrar aeronaves por categoria;
- Exibir posições em um mapa interativo;
- Consultar a trajetória de uma aeronave pelo código ICAO24;
- Gerar mapas utilizando a biblioteca Folium;
- Utilizar autenticação opcional para a API.

### | Dashboard de Exploração Espacial
Localizado em [`nivel4/nivel4_nasa/painel_nasa.py`](./nivel4/nivel4_nasa/painel_nasa.py).

Utiliza APIs da NASA, da EONET e do Exoplanet Archive para:
- Consultar asteroides próximos da Terra;
- Comparar distância, velocidade e tamanho dos asteroides;
- Exibir a imagem astronômica do dia;
- Analisar exoplanetas por método de descoberta;
- Exibir eventos naturais recentes em um mapa;
- Gerar um dashboard HTML com abas interativas.

## Tecnologias utilizadas
- Python
- Requests
- Pandas
- Matplotlib
- Seaborn
- Plotly
- Folium
- Python-dotenv

## Estrutura do projeto

```
ed-ams1-apis-externas/
├── nivel3/
│   ├── nivel3_agro/        monitor_agro_clima.py
│   ├── nivel3_compras/     painel_compras.py
│   ├── nivel3_economia/    dashboard_economia.py
│   ├── saidas/             gráficos e mapas gerados
│   └── .cache/             cache das requisições (não versionar)
├── nivel4/
│   ├── nivel4_camara/      camara_legislativo.py
│   ├── nivel4_opensky/     rastreador_voos.py
│   ├── nivel4_nasa/        painel_nasa.py
│   └── saidas/             gráficos e mapas gerados
├── .env.example
├── requirements.txt
└── README.md
```

## Como baixar & visualizar o projeto
Clone o repositório utilizando o Git:

```bash
git clone https://github.com/nanda-pereira/ed-ams1-apis-externas.git
cd ed-ams1-apis-externas
```

### Configurar o ambiente
Crie um ambiente virtual:

Windows
```
python -m venv venv
venv\Scripts\activate
```
Linux ou macOS
```
python3 -m venv venv
source venv/bin/activate
```

Instale as dependências:
```
pip install -r requirements.txt
```

### Configuração das APIs
**Nível 3:** nenhuma configuração é necessária. IBGE, Open-Meteo, Compras.gov.br, Banco Central e IPEADATA são abertas e não exigem chave.

**Nível 4:** renomeie o arquivo .env.example para somente .env, removendo o ".example".
Edite o arquivo .env adicionando as suas chaves obtidas nos sites, substituindo os campos:
```
NASA_API_KEY=sua_chave_da_nasa
OPENSKY_CLIENT_ID=seu_client_id_opcional
OPENSKY_CLIENT_SECRET=seu_client_secret_opcional
```
A API da NASA pode ser utilizada com uma chave gratuita obtida em: https://api.nasa.gov/
A OpenSky pode ser utilizada sem autenticação para consultas básicas.
As credenciais são opcionais e permitem limites de acesso maiores.

## Como executar
Execute os comandos a partir da raiz do repositório, com o ambiente virtual ativado. Cada programa abre um menu interativo no terminal.

## Nível 3

### | Monitor Agro-Climático
```
python nivel3/nivel3_agro/monitor_agro_clima.py
```
O programa permite escolher entre:
- Gráfico de precipitação x produção (solicita UF, cultura, número de anos e, opcionalmente, os meses da safra);
- Mapa de calor da produtividade média por UF (solicita a cultura e o número de anos).

### | Painel de Compras Públicas
```
python nivel3/nivel3_compras/painel_compras.py
```
O programa permite escolher entre:
- Mapa de calor do valor homologado por UF;
- Ranking dos 10 maiores fornecedores, com filtro opcional por ramo de negócio;
- Ranking de órgãos e evolução mensal;
- Fornecedores do SICAF por UF.

O programa solicita o período (padrão: últimos 90 dias) e o limite de páginas por consulta. Períodos longos geram muitas requisições; o cache local evita repeti-las.

### | Indicadores Econômicos
```
python nivel3/nivel3_economia/dashboard_economia.py
```
O programa permite escolher entre:
- Comparar até 5 indicadores em um gráfico normalizado (base 100);
- Calcular a correlação entre 2 indicadores;
- Buscar séries no IPEADATA pelo nome.

Os gráficos e mapas gerados serão salvos em: nivel3/saidas/

## Nível 4

### | Câmara dos Deputados
```
python nivel4/nivel4_camara/camara_legislativo.py
```
O programa solicitará:
- O tema da pesquisa;
- O ano desejado.
Ao final, os gráficos e arquivos gerados serão salvos em: nivel4/saidas/

### | Rastreador de Voos - OpenSky
```
python nivel4/nivel4_opensky/rastreador_voos.py
```
O programa permite escolher entre:
- Visualizar aeronaves sobrevoando o Brasil;
- Consultar a trajetória de uma aeronave utilizando o ICAO24.
Os mapas são gerados em formato HTML dentro da pasta: nivel4/saidas/

### | NASA
```
python nivel4/nivel4_nasa/painel_nasa.py
```
O programa permite escolher entre:
- Gerar um gráfico sobre asteroides próximos da Terra;
- Criar um dashboard com APOD, exoplanetas e eventos naturais.
Os resultados são salvos em: nivel4/saidas/

## Objetivos do projeto
Este projeto foi desenvolvido para praticar:
- Consumo de APIs REST;
- Autenticação opcional;
- Paginação de dados;
- Tratamento de JSON aninhado;
- Organização e análise de dados com Pandas;
- Séries temporais, normalização e correlação entre datasets distintos;
- Criação de gráficos estatísticos;
- Criação de mapas interativos;
- Geração de dashboards em HTML;
- Uso de dados públicos reais para análise.

## Fontes dos dados

### Nível 3
- [IBGE - API de Dados Agregados (SIDRA)](https://servicodados.ibge.gov.br/api/docs/agregados)
- [IBGE - API de Malhas Geográficas](https://servicodados.ibge.gov.br/api/docs/malhas)
- [Open-Meteo - Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [API de Dados Abertos do Compras.gov.br](https://dadosabertos.compras.gov.br/swagger-ui/index.html)
- [Banco Central - Sistema Gerenciador de Séries Temporais (SGS)](https://dadosabertos.bcb.gov.br/)
- [IPEADATA](http://www.ipeadata.gov.br/)

### Nível 4
- [API de Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/)
- [OpenSky Network](https://opensky-network.org/)
- [NASA Open APIs](https://api.nasa.gov/)
- [NASA EONET](https://eonet.gsfc.nasa.gov/)
- [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/)