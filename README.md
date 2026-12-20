# Spark ALS Movie Recommender

Scalable movie recommendation engine on a self-hosted, multi-node Apache Spark and Hadoop HDFS cluster.

![Spark](https://img.shields.io/badge/Apache%20Spark-3.5.10-E25A1C)
![Hadoop](https://img.shields.io/badge/Hadoop-3.3.6-66CCFF)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/License-MIT-green)

> **Status:** planning complete, cluster setup in progress. Sections marked _planned_ are not built yet.

## Overview

The project predicts how users would rate movies they have not seen, then recommends the best matches. It trains an ALS (Alternating Least Squares) matrix factorization model with Spark MLlib on the MovieLens 1M dataset. Storage and training are both spread across several laptops on one local network.

## Architecture

```mermaid
flowchart TB
    subgraph M["master"]
        NN["HDFS NameNode"]
        SM["Spark Master"]
        DR["Spark Driver"]
    end
    subgraph W1["worker1"]
        DN1["HDFS DataNode"]
        EX1["Spark Worker + Executor"]
    end
    subgraph W2["worker2"]
        DN2["HDFS DataNode"]
        EX2["Spark Worker + Executor"]
    end
    NN --- DN1
    NN --- DN2
    SM --- EX1
    SM --- EX2
    DR -->|tasks| EX1
    DR -->|tasks| EX2
    DN1 -->|ratings blocks| EX1
    DN2 -->|ratings blocks| EX2
```

## Features

- Distributed ALS training on a Spark Standalone cluster (_planned_)
- Recommendations for new users from a simple CSV of favourite movies (_planned_)
- Scalability benchmarks across different worker counts (_planned_)
- Fault-tolerance tests for Spark and HDFS (_planned_)

## Tech stack

| Component | Version |
|---|---|
| Ubuntu | 22.04 LTS |
| OpenJDK | 11 |
| Hadoop (HDFS) | 3.3.6 |
| Apache Spark | 3.5.10 (pre-built for Hadoop 3) |
| Python | 3.10+ |
| PySpark | 3.5.10 |

## Results

_Planned:_ RMSE, scalability chart and sample recommendations.

## Quick start

The full setup guide is in [docs/MANUAL.md](docs/MANUAL.md). It is written phase by phase as the cluster is built.

## Project structure

```
├── config/     Hadoop and Spark configuration files
├── docs/       Setup manual and images
├── input/      Example input for new-user recommendations
├── notebooks/  Single-machine test on Google Colab
├── results/    Timings, metrics and charts
├── scripts/    Cluster setup and data preparation scripts
└── src/        Training and recommendation code
```

## Future work

- Web UI
- Docker-based cluster
- MovieLens 25M

## Acknowledgements

Initially developed by Group 07 as part of a Parallel & Distributed Computing course.

This project uses the MovieLens 1M dataset from [GroupLens](https://grouplens.org/datasets/movielens/1m/):

> F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4, Article 19. https://doi.org/10.1145/2827872

## License

[MIT](LICENSE)
