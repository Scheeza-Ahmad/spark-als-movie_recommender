# Spark ALS Movie Recommender

Scalable movie recommendation engine on a self-hosted, multi-node Apache Spark and Hadoop HDFS cluster.

![Spark](https://img.shields.io/badge/Apache%20Spark-3.5.10-E25A1C)
![Hadoop](https://img.shields.io/badge/Hadoop-3.3.6-66CCFF)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/License-MIT-green)

> **Status:** training and recommendation code tested on one machine (Google Colab). Cluster setup scripts written; the multi-laptop run is next. Sections marked _planned_ are not built yet.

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

- ALS training with hyperparameter search on a validation split, tested on one machine; cluster run _planned_
- Recommendations for new users from a simple CSV of favourite movies, with forgiving title matching
- Scripted, checksum-verified installation of Java, Hadoop and Spark on every node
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

First run on one machine (Google Colab, `local[*]`), MovieLens 1M split 70/10/20:

| Model | Test RMSE |
|---|---|
| Always predict the average rating | 1.119 |
| ALS, rank 20, regParam 0.05, 10 iterations | **0.860** |

The four settings tried on the validation set, and the timings, are in [results/metrics_colab.json](results/metrics_colab.json). For a user who liked *Toy Story*, *A Bug's Life*, *Aladdin*, *The Lion King* and *Babe*, and disliked *The Terminator*, the top three recommendations are *Toy Story 2*, *Mulan* and *Tarzan* ([full list](results/recommendations_colab.txt)).

_Planned:_ the same run on the cluster, and a scalability chart for 1, 2 and 3 workers.

## Quick start

The full setup guide is in [docs/MANUAL.md](docs/MANUAL.md). In short, after Ubuntu 22.04 and the network are set up on every laptop:

```bash
# [ALL NODES]
git clone https://github.com/Scheeza-Ahmad/spark-als-movie_recommender.git
cd spark-als-movie_recommender
bash scripts/install_software.sh
bash scripts/configure_node.sh

# [MASTER]
bash scripts/setup_ssh.sh master worker1 worker2
hdfs namenode -format -nonInteractive   # once only
bash scripts/start_cluster.sh
```

To try the code on one machine first, open [notebooks/colab_test.ipynb](https://colab.research.google.com/github/Scheeza-Ahmad/spark-als-movie_recommender/blob/main/notebooks/colab_test.ipynb) in Google Colab.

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
