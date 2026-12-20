# spark-als-movie-recommender — Project Phases

> Scalable movie recommendation engine on a self-hosted multi-node Apache Spark + Hadoop HDFS cluster.
> (Initially built for the PDC course mini-project, Group 07 — repo ko professional portfolio project ki tarah rakha gaya hai.)

**Framework:** Apache Spark (MLlib) | **Dataset:** MovieLens 1M | **Algorithm:** ALS (Collaborative Filtering)
**Cluster:** Laptops via LAN/Wi-Fi (1 Master + Workers)

> Har phase ke 3 hisse hain:
> - **Samajhna (Concept)** — kaam shuru karne se pehle kya samajhna hai
> - **Karna (Tasks)** — asal kaam
> - **Check (Done when)** — kaise pata chale ke phase mukammal ho gaya
>
> Har phase ke end par **Manual mein kya likhna hai** bhi diya hai, kyunke 60% marks manual ke hain aur 40% is par ke doosra group usay follow kar sake.

---

## Phase 0 — Planning aur Basic Concepts

**Samajhna:**
- Distributed computing kya hai, ek laptop ke bajaye cluster kyun
- Master/Worker architecture
- HDFS kya hai (NameNode, DataNode, blocks, replication)
- Spark kya hai (Driver, Executors, RDD/DataFrame, lazy evaluation)
- Spark Standalone vs YARN (hum **Spark Standalone + HDFS** use karenge, simple rehta hai)
- ALS aur Collaborative Filtering ka idea

**Karna:**
- Team members ke laptops ki list banao: RAM, CPU, OS, storage
- Decide karo kaun sa laptop **Master** hoga (sabse zyada RAM wala)
- Sab laptops par ek hi OS: **Ubuntu 22.04** (native, dual-boot ya VirtualBox VM with *Bridged Adapter*)
- Versions fix karo (sab laptops par same):
  - OpenJDK **11**
  - Hadoop **3.3.6**
  - Spark **3.5.x** (pre-built for Hadoop 3)
  - Python **3.10+**, PySpark same version as Spark
- GitHub repo banao (structure Phase 12 mein hai)

**Check:** Har member ko pata hai ke uska laptop kya role karega, aur versions ki table ready hai.

**Manual mein:** Architecture overview, hardware table, software versions table.

---

## Phase 1 — Network Setup

**Samajhna:**
- IP address, subnet, static vs dynamic IP
- Hostname aur `/etc/hosts` kyun zaroori hai
- Firewall/ports — Hadoop/Spark ko kaun se ports chahiye

**Karna:**
- Saare laptops **ek hi Wi-Fi/LAN** par (mobile hotspot ya router; university Wi-Fi aksar client isolation karta hai — avoid)
- Har laptop ka IP note karo (`ip a`), behtar ho to **static IP / DHCP reservation**
- Hostnames set karo: `master`, `worker1`, `worker2`, ...
- Har laptop ki `/etc/hosts` mein saare nodes add karo
- `127.0.1.1 master` wali line hata do (warna services galat interface par bind hoti hain)
- Firewall: lab ke liye `ufw disable` ya zaroori ports allow (9000, 9870, 9866, 7077, 8080, 8081, 4040)

**Check:** Har laptop se `ping master`, `ping worker1` waghera chal raha hai.

**Manual mein:** IP table, `/etc/hosts` ka exact content, troubleshooting (ping fail ho to kya karein).

---

## Phase 2 — Users aur Passwordless SSH

**Samajhna:**
- SSH kya hai, public/private key
- Master ko workers par services start karne ke liye password-less SSH kyun chahiye

**Karna:**
- Har laptop par same user banao: `hadoop`
- `openssh-server` install karo
- Master par `ssh-keygen`, phir `ssh-copy-id hadoop@worker1` (har worker + khud master)

**Check:** Master se `ssh worker1` bina password ke login ho jata hai.

**Manual mein:** Exact commands + "Permission denied" ka fix.

---

## Phase 3 — Java Installation

**Samajhna:** Hadoop aur Spark JVM par chalte hain; `JAVA_HOME` kya hota hai.

**Karna (har laptop par):**
- `sudo apt install openjdk-11-jdk`
- `~/.bashrc` mein `JAVA_HOME` set karo

**Check:** `java -version` aur `echo $JAVA_HOME` sab laptops par same output.

**Manual mein:** Commands + `.bashrc` lines.

---

## Phase 4 — Hadoop HDFS Setup

**Samajhna:**
- NameNode (master) vs DataNode (workers)
- Config files: `core-site.xml`, `hdfs-site.xml`, `hadoop-env.sh`, `workers`
- Replication factor (hum 2 rakhenge)
- NameNode format sirf **ek dafa** kyun

**Karna:**
- Hadoop download + extract `/opt/hadoop` (har laptop)
- Env variables: `HADOOP_HOME`, `PATH`
- Configs master par likho, phir `scp` se workers par copy karo
- `hdfs namenode -format` (sirf master, sirf pehli dafa)
- `start-dfs.sh`

**Check:**
- `jps` → master par `NameNode`, workers par `DataNode`
- Browser: `http://master:9870` → saare DataNodes "Live" dikhein
- `hdfs dfs -mkdir /test` aur file put/get kaam kare

**Manual mein:** Har config file ka poora content + har setting ka matlab, screenshot of 9870 UI.

---

## Phase 5 — Spark Cluster Setup (Standalone)

**Samajhna:**
- Spark Master vs Spark Worker vs Driver vs Executor
- `spark-env.sh`, `workers` file, `spark-defaults.conf`
- Spark HDFS se data kaise padhta hai (`hdfs://master:9000/...`)

**Karna:**
- Spark download + extract `/opt/spark` (har laptop)
- `SPARK_HOME`, `PYSPARK_PYTHON` set karo
- `spark-env.sh`: `SPARK_MASTER_HOST=master`, worker memory/cores
- `workers` file mein worker hostnames
- `start-master.sh` + `start-workers.sh`
- `pip install pyspark==<same version> numpy` (har laptop)

**Check:**
- `http://master:8080` par saare workers ALIVE
- `spark-submit --master spark://master:7077` se SparkPi example chal jaye
- Ek chhota PySpark script HDFS se file padh le

**Manual mein:** Configs, start/stop commands, UI screenshots.

---

## Phase 6 — Dataset (MovieLens 1M) Tayyar Karna

**Samajhna:**
- Files: `ratings.dat` (UserID::MovieID::Rating::Timestamp), `movies.dat`, `users.dat`
- `::` separator kyun masla hai, CSV mein convert karna
- Data HDFS mein kyun rakhna hai (har node access kar sake)

**Karna:**
- grouplens.org se `ml-1m.zip` download
- Script `scripts/prepare_data.py`: `.dat` → `ratings.csv`, `movies.csv` (encoding `latin-1`)
- `hdfs dfs -put` → `/movielens/`

**Check:** `hdfs dfs -ls /movielens` aur Spark mein `ratings.count()` = **1,000,209**

**Manual mein:** Download link, conversion command, expected counts.

---

## Phase 7 — ALS Model Train Karna

**Samajhna:**
- Training/test split (80/20)
- ALS parameters: `rank`, `maxIter`, `regParam`, `coldStartStrategy="drop"`
- RMSE kya hai (prediction ki ghalti ka average)
- Spark ALS cluster par kaise distribute hota hai (user/item blocks, partitions)
- Checkpointing (lambi iterations mein lineage chhoti rakhne ke liye)

**Karna:**
- `src/train_als.py`:
  - HDFS se ratings load
  - split → train ALS → test par RMSE
  - Thori hyperparameter tuning (rank 10/20, regParam 0.05/0.1)
  - Best model HDFS par save: `/models/als_best`
- `spark-submit --master spark://master:7077` se chalao

**Check:** RMSE taqreeban **0.85–0.90** ke aas paas, model HDFS mein saved.

**Manual mein:** Script ki explanation, command, expected output, RMSE result.

---

## Phase 8 — Naye User ke liye Recommendations (Portability Test ka core)

**Samajhna:**
- **Cold start problem:** naya user model mein nahi hota
- Solution: naye user ki ratings ko data mein naye `userId` (e.g. 99999) ke saath add karke model re-train karna (1M dataset par cluster mein jaldi ho jata hai)
- Already-rated movies ko recommendations se nikalna

**Karna:**
- `input/my_favorites.csv` format: `movie_title,rating` (example file ke saath)
- `src/recommend_new_user.py`:
  - Movie titles ko `movies.csv` se match karke `movieId` nikalo (partial match + "not found" warning)
  - Naye user ki ratings append → ALS train → top 10 recommendations (title + genre + predicted score)
- Ek simple wrapper: `./run_recommend.sh input/my_favorites.csv`

**Check:** Kisi aur ki favorites file daal kar sensible recommendations aati hain (e.g. Toy Story pasand → animated/family movies).

**Manual mein:** Input file ka format, example input aur expected output — **ye wohi hissa hai jo doosra group test karega**, sabse clear yehi hona chahiye.

---

## Phase 9 — Scalability, Fault Tolerance aur Comparison

**Samajhna:** Speedup kya hota hai; Spark lost executor/task ko dobara kaise chalata hai; HDFS replication data ko kaise bachata hai.

**Karna:**
- Training time note karo: 1 worker vs 2 workers vs 3 workers (table + chart)
- Fault tolerance: job ke beech ek worker band karo → job phir bhi complete ho (logs/screenshot)
- HDFS: ek DataNode band karke file ab bhi read ho rahi hai
- (Optional) Hadoop MapReduce vs Spark ka chhota comparison note — iterative algorithms mein Spark ka in-memory caching kyun tez hai

**Check:** Results table + screenshots ready.

**Manual mein:** Results section, graph, observations.

---

## Phase 10 — Manual (Lab Manual) Likhna

**Structure:**
1. Introduction aur objectives
2. Architecture diagram (nodes, IPs, services, data flow)
3. Prerequisites (hardware, OS, versions)
4. Step-by-step: Network → SSH → Java → Hadoop → Spark (Phases 1–5)
5. Dataset preparation (Phase 6)
6. Running the model (Phase 7)
7. **Portability test guide** (Phase 8) — "apni movies daalo aur recommendations lo"
8. Results (Phase 9)
9. **Troubleshooting** (common errors + fixes)
10. Start/Stop cheat sheet

**Check:** Har command copy-paste ho sakti hai, har jagah expected output likha hai.

---

## Phase 11 — Dry Run (Portability Rehearsal)

**Karna:**
- Team ka koi member (ya dost) **sirf manual** dekh kar fresh laptop/VM par setup kare
- Jahan atke, manual theek karo

**Check:** Bina zabani madad ke poora project chal jata hai. Yehi 40% marks bachata hai.

---

## Phase 12 — GitHub par Push (Professional Repo)

**Repo name:** `spark-als-movie-recommender`

**Description:**
> Scalable movie recommendation engine built on a self-hosted multi-node Apache Spark + Hadoop HDFS cluster. Implements distributed collaborative filtering (ALS matrix factorization) with Spark MLlib on MovieLens 1M, with cold-start support for new users, scalability benchmarks, and fault-tolerance testing.

**Topics:** `apache-spark` `pyspark` `hadoop` `hdfs` `spark-mllib` `recommender-system` `collaborative-filtering` `matrix-factorization` `distributed-systems` `big-data` `machine-learning` `movielens`

**README.md ke sections (is order mein):**
1. Project title + one-line tagline + badges (Spark, Python, License)
2. Overview — project kya karta hai, kyun distributed
3. Architecture diagram (Master/Workers, HDFS, Spark, data flow)
4. Features (distributed ALS, cold-start new-user recommendations, benchmarks, fault tolerance)
5. Tech stack (versions ke saath)
6. Results — RMSE, scalability chart (1 vs 2 vs 3 workers), sample recommendations
7. Quick start (short) + poore setup guide ka link `docs/MANUAL.md`
8. Project structure
9. Future work (web UI, Docker, MovieLens 25M)
10. Acknowledgements — *"Initially developed as part of a Parallel & Distributed Computing course."* + MovieLens/GroupLens citation
11. License

**Professional touches:**
- `LICENSE` file (MIT)
- Commit messages conventional style mein: `feat: add ALS training pipeline`, `docs: add HDFS setup guide`, `fix: correct hosts config`
- Screenshots aur charts `docs/images/` mein, README mein embed
- Course/group ka naam sirf Acknowledgements mein

**Repo structure:**
```
spark-als-movie-recommender/
├── README.md              # professional overview + manual ka link
├── LICENSE                # MIT
├── docs/
│   ├── MANUAL.md          # poora lab manual
│   └── images/            # diagrams, screenshots
├── config/
│   ├── hadoop/            # core-site.xml, hdfs-site.xml, workers, hadoop-env.sh
│   └── spark/             # spark-env.sh, workers, spark-defaults.conf
├── scripts/
│   ├── setup_node.sh      # Java/Hadoop/Spark install helper
│   ├── prepare_data.py
│   └── start_cluster.sh / stop_cluster.sh
├── src/
│   ├── train_als.py
│   └── recommend_new_user.py
├── input/
│   └── my_favorites_example.csv
├── results/               # timings, RMSE, charts
├── .gitignore
└── requirements.txt
```

**Push na karo:** MovieLens dataset files (license redistribution allow nahi karta — sirf download link do), Hadoop/Spark binaries, `.tar.gz` files, trained model folders, SSH keys, logs.
