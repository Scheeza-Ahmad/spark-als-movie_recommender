# Setup Manual

This manual takes you from blank laptops to a running Spark and HDFS cluster that recommends movies. Follow the sections in order.

Every command is tagged with the machine it runs on:

| Tag | Run it on |
|---|---|
| `[MASTER]` | The master laptop only |
| `[WORKER]` | Each worker laptop |
| `[ALL NODES]` | Every laptop, including the master |

## 1. Architecture and planning

### 1.1 What the cluster does

One laptop is the **master** and the others are **workers**. Two systems run side by side on them:

| System | Job | On the master | On each worker |
|---|---|---|---|
| Hadoop HDFS | Stores the data | NameNode: knows which block is on which laptop | DataNode: holds the actual blocks |
| Apache Spark | Processes the data | Spark Master: assigns workers to a job | Spark Worker: starts executors, which run the tasks |

The **driver** is the program you start with `spark-submit`. It splits the work into tasks and sends them to the executors. In this manual the driver always runs on the master.

```mermaid
flowchart TB
    subgraph M["master"]
        NN["NameNode"]
        SM["Spark Master"]
        DR["Driver (spark-submit)"]
    end
    subgraph W1["worker1"]
        DN1["DataNode"]
        EX1["Spark Worker + Executor"]
    end
    subgraph W2["worker2"]
        DN2["DataNode"]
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

### 1.2 Data flow

1. `ratings.dat` and `movies.dat` are downloaded on the master and converted to CSV.
2. The CSV files are copied into HDFS. Each block is stored on two laptops (replication = 2).
3. The driver asks Spark for executors on the workers.
4. The executors read the ratings from HDFS and train the ALS model together.
5. The trained model is saved to HDFS, and the recommendations are printed on the master.

### 1.3 Hardware

Fill in one row per laptop before you start. Give the master role to the laptop with the most RAM.

| Hostname | Role | Model | CPU | RAM | Free disk | Ubuntu runs as |
|---|---|---|---|---|---|---|
| `master` (provisional) | Master | HP ZBook 14u G5 | i7-8650U, 4 cores | 16 GB | 33 GB | To be decided |
| `worker1` | Worker | | | | | |
| `worker2` | Worker | | | | | |

You need at least two DataNodes, because each block is stored twice. With only two laptops, the master must also run a DataNode and a Spark Worker.

### 1.4 Software versions

Install exactly these versions on **every** laptop. Mismatched versions are a common cause of cluster errors.

| Software | Version | Source |
|---|---|---|
| Ubuntu | 22.04 LTS | https://releases.ubuntu.com/22.04/ |
| OpenJDK | 11 | `apt` package `openjdk-11-jdk` |
| Hadoop | 3.3.6 | https://archive.apache.org/dist/hadoop/common/hadoop-3.3.6/hadoop-3.3.6.tar.gz |
| Spark | 3.5.10, pre-built for Hadoop 3 | https://archive.apache.org/dist/spark/spark-3.5.10/spark-3.5.10-bin-hadoop3.tgz |
| Python | 3.10+ (Ubuntu 22.04 ships 3.10) | Included with Ubuntu |
| PySpark | 3.5.10 | `pip` |
| NumPy | 1.26.4 (PySpark 3.5 needs NumPy 1.x) | `pip` |

The Hadoop download is about 730 MB and the Spark download is about 400 MB.

### 1.5 Ready to continue?

- [ ] Every laptop has a row in the hardware table
- [ ] Every laptop has a role and a hostname
- [ ] Everyone on the team has the same versions table
