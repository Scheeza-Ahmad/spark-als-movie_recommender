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

Fill in one row per laptop before you start. The master only coordinates: it keeps the HDFS file list and hands out tasks, while the workers do the training. So give the worker roles to the laptops with the most CPU cores and RAM. The master's VM needs at least 4 GB of RAM.

| Hostname | Role | Model | CPU | RAM | Free disk | Ubuntu runs as |
|---|---|---|---|---|---|---|
| `master` (provisional) | Master | HP ZBook 14u G5 | i7-8650U, 4 cores | 16 GB | 256 GB (D:), 33 GB (C:) | To be decided |
| `worker1` | Worker | To be confirmed | i5-1135G7, 4 cores | 12 GB | To be confirmed | To be decided |
| `worker2` | Worker | Lenovo 83HR | i7-13620H, 10 cores | 24 GB | 628 GB (C:) | To be decided |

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

## 2. Network setup

At the end of this section, every laptop can reach every other laptop by name (`master`, `worker1`, `worker2`). Hadoop and Spark use these names in all their settings.

The examples use these addresses. Replace them with your own everywhere they appear.

| Hostname | Example IP | Your IP |
|---|---|---|
| `master` | 192.168.1.50 | |
| `worker1` | 192.168.1.51 | |
| `worker2` | 192.168.1.52 | |

### 2.1 Install Ubuntu 22.04 `[ALL NODES]`

Skip this step if the laptop already runs Ubuntu 22.04. Otherwise choose one option:

- **Dual boot:** Ubuntu runs directly on the laptop. It is faster, but you must partition the disk. Back up your files first.
- **VirtualBox VM:** Ubuntu runs in a window inside Windows. It is safer and easier to undo.

For a VirtualBox VM, use these settings:

| Setting | Value |
|---|---|
| Memory | About half of the laptop's RAM, at least 4 GB |
| Processors | 2 or more |
| Disk | 40 GB, on a drive that has the space |
| Network > Adapter 1 > Attached to | **Bridged Adapter** |
| Network > Adapter 1 > Name | The laptop's Wi-Fi or Ethernet card |

Bridged Adapter makes the VM a separate device on your Wi-Fi, with its own IP address. With the default setting (NAT), the other laptops cannot reach it.

If you copy one VM to several laptops, generate a new MAC address for each copy. Otherwise two laptops can get the same IP address.

Check the version:

```bash
lsb_release -d
```

Expected output (the last number may differ):

```
Description:	Ubuntu 22.04.5 LTS
```

### 2.2 Join the same network `[ALL NODES]`

Connect every laptop to the same Wi-Fi router, network switch or mobile hotspot. Avoid university Wi-Fi: it often blocks devices from talking to each other.

### 2.3 Find each laptop's IP address `[ALL NODES]`

```bash
ip -4 -br addr
```

Example output:

```
lo               UNKNOWN        127.0.0.1/8
wlp2s0           UP             192.168.1.50/24
```

Ignore `lo`. The address on the other line, without `/24`, is the laptop's IP. Write it in the table above. The first three numbers should be the same on every laptop (here `192.168.1`).

### 2.4 Keep the addresses from changing

Routers can give a laptop a different IP after a restart, and then the cluster stops working. To prevent this, open your router's admin page, find **DHCP reservation** (also called address reservation) and reserve the current IP for each laptop.

If you use a mobile hotspot, you usually cannot reserve addresses. Repeat step 2.3 each time you connect, and update `/etc/hosts` (step 2.5) if an address has changed.

### 2.5 Map names to addresses `[ALL NODES]`

`/etc/hosts` is the laptop's own list of names and IP addresses. First make a backup:

```bash
sudo cp /etc/hosts /etc/hosts.backup
```

Delete the `127.0.1.1` line. Ubuntu adds it by default, and it makes the laptop's name point back to itself. Hadoop and Spark would then listen where no other laptop can reach them.

```bash
sudo sed -i '/^127\.0\.1\.1/d' /etc/hosts
```

Add the cluster entries. Put your own IP addresses in before you run this, and run it only once per laptop:

```bash
sudo tee -a /etc/hosts <<'HOSTS'
192.168.1.50  master
192.168.1.51  worker1
192.168.1.52  worker2
HOSTS
```

Check the file:

```bash
cat /etc/hosts
```

It should contain `127.0.0.1 localhost`, your cluster entries and no `127.0.1.1` line. The cluster entries must be identical on every laptop.

### 2.6 Set each laptop's hostname

Run one command on each laptop:

`[MASTER]`

```bash
sudo hostnamectl set-hostname master
```

`[WORKER]` (use `worker2` on the second worker, and so on)

```bash
sudo hostnamectl set-hostname worker1
```

Close the terminal, open a new one and check:

```bash
hostname
```

Expected output on the master: `master`

### 2.7 Let the laptops through the firewall `[ALL NODES]`

Check whether Ubuntu's firewall is on:

```bash
sudo ufw status
```

If it says `Status: inactive`, go to step 2.8. If it says `Status: active`, allow traffic from your own network. Use your own first three numbers:

```bash
sudo ufw allow from 192.168.1.0/24
```

Expected output: `Rule added`

This keeps the firewall on for everyone outside your network. Allowing the whole local network is simpler than listing ports, because Spark also picks random ports while a job runs. These are the fixed ones:

| Port | Used by |
|---|---|
| 9000 | HDFS NameNode (file system address) |
| 9870 | HDFS web page |
| 9866 | HDFS DataNode (data transfer) |
| 7077 | Spark Master |
| 8080 | Spark Master web page |
| 8081 | Spark Worker web page |
| 4040 | Web page of the running Spark job |

### 2.8 Check the network `[ALL NODES]`

Get the project files:

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/Scheeza-Ahmad/spark-als-movie_recommender.git
cd spark-als-movie_recommender
```

Run the check with all your hostnames:

```bash
bash scripts/check_network.sh master worker1 worker2
```

Expected output on the master:

```
[ OK ] This laptop's hostname is 'master'
[ OK ] master (192.168.1.50) answers
[ OK ] worker1 (192.168.1.51) answers
[ OK ] worker2 (192.168.1.52) answers

All checks passed on master.
```

Every line must say `[ OK ]` on **every** laptop before you continue. A failed line also prints how to fix it.

### 2.9 Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `ping: worker1: Name or service not known` | `worker1` is missing from `/etc/hosts` | Repeat step 2.5 on the laptop that shows the error |
| `Destination Host Unreachable` | The other laptop is off, on another network, or its IP has changed | Run step 2.3 on it and compare the address with `/etc/hosts` |
| No reply, but the address is correct | A firewall or the Wi-Fi blocks devices from each other | Repeat step 2.7. If it still fails, try a mobile hotspot |
| The VM's IP starts with `10.0.2` | VirtualBox is using NAT | Change the adapter to Bridged Adapter and restart the VM |
| Two laptops have the same IP | The VM was copied with its MAC address | Shut down one VM, generate a new MAC address in its network settings and start it again |
| `sudo: unable to resolve host` | The hostname is not in `/etc/hosts` | Check the spelling in steps 2.5 and 2.6 |

## 3. Passwordless SSH

At the end of this section, the master can log in to every laptop, itself included, without a password. Hadoop and Spark use SSH to start the DataNodes and Workers on the other laptops.

### 3.1 Same user on every laptop `[ALL NODES]`

Every laptop needs a user called `hadoop`. If you followed section 2.1, you created it while installing Ubuntu. Check:

```bash
whoami
```

Expected output: `hadoop`

If it prints another name, create the user, then log out and log in as `hadoop`:

```bash
sudo adduser hadoop
sudo usermod -aG sudo hadoop
```

### 3.2 Make sure the SSH server runs `[ALL NODES]`

```bash
sudo apt install -y openssh-server
systemctl is-active ssh
```

Expected output: `active`

### 3.3 Copy the master's key to every laptop `[MASTER]`

The workers must be switched on and pass the network check (section 2.8). In the project folder, run:

```bash
bash scripts/setup_ssh.sh master worker1 worker2
```

The script creates a key if there is none, and asks for the `hadoop` password of each laptop once. Expected output at the end:

```
Checking:
[ OK ] ssh master -> master
[ OK ] ssh worker1 -> worker1
[ OK ] ssh worker2 -> worker2
```

`master` is in the list on purpose: Hadoop also logs in to the master itself.

### 3.4 Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `Connection refused` | The SSH server is not running on that laptop | Run step 3.2 on it |
| `Permission denied (publickey,password)` | Wrong password, or the user is not `hadoop` | Check `whoami` on that laptop (step 3.1) and try again |
| `Host key verification failed` or `REMOTE HOST IDENTIFICATION HAS CHANGED` | Ubuntu was reinstalled on that laptop, so its key changed | On the master: `ssh-keygen -R worker1` (use the laptop's name), then run step 3.3 again |
| `[FAIL] ... still asks for a password` | Wrong permissions on the worker's `~/.ssh` folder | On that laptop: `chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys` |

## 4. Install Java, Hadoop and Spark

At the end of this section, every laptop has the versions from section 1.4 in the same folders: Java 11, Hadoop in `/opt/hadoop`, Spark in `/opt/spark`.

### 4.1 Run the install script `[ALL NODES]`

In the project folder, as the `hadoop` user:

```bash
bash scripts/install_software.sh
```

It asks for your password once (for `sudo`), then:

1. Installs Java 11, the SSH server, `pip`, `wget`, `git` and `rsync` with `apt`.
2. Downloads Hadoop 3.3.6 and Spark 3.5.10 into `~/downloads` and checks their SHA-512 checksums against the ones Apache publishes.
3. Unpacks them to `/opt/hadoop` and `/opt/spark`, owned by `hadoop`.
4. Installs NumPy 1.26.4 for Python 3.
5. Writes the environment variables (`JAVA_HOME`, `HADOOP_HOME`, `SPARK_HOME`, `PATH`, ...) to `/etc/profile.d/cluster-env.sh` and loads that file from `~/.bashrc`.

The downloads are about 1.1 GB. Expected output at the end:

```
==> Installed versions
openjdk version "11.0.xx" ...
Hadoop 3.3.6
Spark version 3.5.10
NumPy 1.26.4

Done. Open a new terminal (or run: source /etc/profile.d/cluster-env.sh) before the next step.
```

The script is safe to run again. Software that is already installed in the right version is skipped, so it also completes an installation that was started by hand.

### 4.2 Check the installation `[ALL NODES]`

Open a new terminal and run:

```bash
java -version
hadoop version
spark-submit --version
echo $HADOOP_HOME $SPARK_HOME
```

Expected: Java 11, `Hadoop 3.3.6`, `version 3.5.10`, and `/opt/hadoop /opt/spark`. All laptops must show the same versions.

### 4.3 Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `checksum ... does not match` | The file arrived damaged | Run the script again; it deleted the file and downloads it again |
| `the download of ... stopped` or `could not download ....sha512` | The internet connection dropped | Run the script again; a half-finished download continues where it stopped |
| `/opt/hadoop exists but is not Hadoop 3.3.6` | Another version was installed earlier | `sudo mv /opt/hadoop /opt/hadoop.old` (or `/opt/spark`), then run the script again |
| `hadoop: command not found` | The terminal was opened before the script ran | Open a new terminal, or run `source /etc/profile.d/cluster-env.sh` |
| `Could not get lock /var/lib/dpkg/lock` | Ubuntu is installing updates in the background | Wait a few minutes and run the script again |
| `wget: unable to resolve host address` | No internet in the VM | Check the VM's network (section 2.9) |

## 5. HDFS

At the end of this section, HDFS runs with a NameNode on the master and a DataNode on each worker, and every file is stored on two laptops.

### 5.1 Settings

The settings are in [`config/hadoop/`](../config/hadoop/). They are the same on every laptop:

| File | Setting | Value | Why |
|---|---|---|---|
| `core-site.xml` | `fs.defaultFS` | `hdfs://master:9000` | Every laptop finds the NameNode here |
| `core-site.xml` | `hadoop.tmp.dir` | `/home/hadoop/hadoop_data` | The default, `/tmp`, is emptied at every reboot |
| `hdfs-site.xml` | `dfs.replication` | `2` | Each block is kept on two DataNodes |
| `hdfs-site.xml` | `dfs.namenode.name.dir` | `${hadoop.tmp.dir}/namenode` | The NameNode's file list (master only) |
| `hdfs-site.xml` | `dfs.datanode.data.dir` | `${hadoop.tmp.dir}/datanode` | The blocks on each DataNode |
| `hdfs-site.xml` | `dfs.namenode.http-address` | `master:9870` | The HDFS web page |
| `hdfs-site.xml` | `dfs.namenode.secondary.http-address` | `master:9868` | The default, `0.0.0.0`, makes the start script fail over SSH |
| `hadoop-env.sh` | `JAVA_HOME` | `/usr/lib/jvm/java-11-openjdk-amd64` | Nodes started over SSH do not read the login settings |
| `workers` | | `worker1`, `worker2` | The laptops that run a DataNode |

With only two laptops, or to use the master's CPU too, add a line `master` to `config/hadoop/workers` and `config/spark/workers`.

### 5.2 Copy the settings `[ALL NODES]`

```bash
bash scripts/configure_node.sh
```

Expected output:

```
Copying settings:
  /opt/hadoop/etc/hadoop/core-site.xml
  ...
  /opt/spark/conf/workers
Creating data folders:
  /home/hadoop/hadoop_data
  /home/hadoop/spark-events
This laptop is worker1 at 192.168.1.51
Done.
```

The last line must show the laptop's network address, not `127.x.x.x`. This also copies the Spark settings used in section 6. Hadoop's original files are kept as `<name>.orig`.

### 5.3 Format HDFS, once `[MASTER]`

This creates an empty file system. Run it **only once**, on the master only:

```bash
hdfs namenode -format -nonInteractive
```

Expected output, near the end:

```
INFO common.Storage: Storage directory /home/hadoop/hadoop_data/namenode has been successfully formatted.
```

Formatting again later gives HDFS a new ID, and the DataNodes refuse to join it (see 5.5).

### 5.4 Start HDFS and check it `[MASTER]`

```bash
start-dfs.sh
hdfs dfsadmin -report | grep "Live datanodes"
```

Expected output: `Live datanodes (2):`

Open `http://master:9870` in the master's browser. Under **Datanodes**, both workers are listed as **In service**.

A quick test that writes a file and reads it back:

```bash
hdfs dfs -mkdir -p /test
echo "hello hdfs" | hdfs dfs -put - /test/hello.txt
hdfs dfs -cat /test/hello.txt
hdfs fsck /test/hello.txt -files -blocks -locations | grep -o "Average block replication:.*"
hdfs dfs -rm -r /test
```

Expected: `hello hdfs`, and `Average block replication: 2.0`.

### 5.5 Troubleshooting

Logs are in `/opt/hadoop/logs/` on each laptop. The newest `hadoop-hadoop-datanode-*.log` or `hadoop-hadoop-namenode-*.log` usually names the problem.

| Problem | Likely cause | Fix |
|---|---|---|
| `Live datanodes (0)` | The workers cannot reach `master:9000` | On a worker, run `bash scripts/check_network.sh master worker1 worker2` and check the firewall (2.7) |
| DataNode log: `Incompatible clusterIDs` | HDFS was formatted again | On that worker: `rm -rf ~/hadoop_data/datanode`, then `stop-dfs.sh` and `start-dfs.sh` on the master |
| `JAVA_HOME is not set and could not be found` | `hadoop-env.sh` was not copied | Run step 5.2 on that laptop |
| `Connection refused` to `master:9000` | `master` points to `127.0.1.1` | Fix `/etc/hosts` (2.5) on every laptop, then restart HDFS |
| `Name node is in safe mode` | HDFS was just started | Wait 30 seconds and try again |
| `Average block replication: 1.0` | Only one DataNode is running | Check the DataNode log on the missing worker |

## 6. Spark cluster

At the end of this section, a Spark Master runs on the master, a Spark Worker on each worker, and a test job runs on the cluster.

### 6.1 Settings

The settings are in [`config/spark/`](../config/spark/). Step 5.2 has already copied them on every laptop.

| File | Setting | Value | Why |
|---|---|---|---|
| `spark-env.sh` | `SPARK_MASTER_HOST` | `master` | The address the Workers connect to (port 7077) |
| `spark-env.sh` | `HADOOP_CONF_DIR` | `/opt/hadoop/etc/hadoop` | Spark can read `hdfs://master:9000/...` |
| `spark-env.sh` | `PYSPARK_PYTHON` | `python3` | The same Python on every laptop |
| `spark-defaults.conf` | `spark.master` | `spark://master:7077` | `spark-submit` uses the cluster by default |
| `spark-defaults.conf` | `spark.executor.memory` / `spark.executor.cores` | `1536m` / `2` | Small executors fit on a 4 GB VM; a bigger VM runs several |
| `spark-defaults.conf` | `spark.driver.memory` | `1g` | The driver runs on the master, next to the NameNode |
| `spark-defaults.conf` | `spark.eventLog.*` | `/home/hadoop/spark-events` | Keeps a record of each job, to compare running times later |
| `workers` | | `worker1`, `worker2` | The laptops that run a Spark Worker |

Each Worker offers all CPU cores of its VM and its RAM minus 1 GB (Spark's defaults).

### 6.2 Start the cluster `[MASTER]`

From now on, one script starts everything (HDFS and Spark) and shows the status:

```bash
bash scripts/start_cluster.sh
```

Expected output at the end:

```
Java processes on each node:
  master   Master NameNode SecondaryNameNode
  worker1  DataNode Worker
  worker2  DataNode Worker

HDFS:  Live datanodes (2)
Spark: 2 alive worker(s)

Web pages: HDFS http://master:9870   Spark http://master:8080
```

At any time, `bash scripts/cluster_status.sh` prints the same status. Open `http://master:8080`: both workers are listed as **ALIVE**, with their cores and memory.

### 6.3 Run a test job `[MASTER]`

Spark's own example estimates π with tasks spread over the workers:

```bash
spark-submit $SPARK_HOME/examples/src/main/python/pi.py 20 2>/dev/null
```

Expected output: `Pi is roughly 3.14...`

While it runs, the job is visible at `http://master:8080` under **Running Applications**.

### 6.4 Stop the cluster `[MASTER]`

```bash
bash scripts/stop_cluster.sh
```

The data in HDFS stays on the laptops and is there again after the next `start_cluster.sh`. Do not format HDFS again.

### 6.5 Troubleshooting

Logs are in `/opt/spark/logs/` on each laptop.

| Problem | Likely cause | Fix |
|---|---|---|
| `Spark: 0 alive worker(s)` | The Workers cannot reach `master:7077` | Check `/etc/hosts` and the firewall (2.5, 2.7) on the worker |
| Worker listed but jobs wait with `Initial job has not accepted any resources` | No Worker has 1.5 GB of free memory or 2 cores | Give the VM more RAM, or lower `spark.executor.memory` in `config/spark/spark-defaults.conf` and repeat 5.2 |
| `Connection refused` from a worker to the master on a high port | The firewall blocks the driver's random ports | Allow the whole local network (2.7) |
| `Python in worker has different version` | Different Python versions on the laptops | Use Ubuntu 22.04 on every laptop (Python 3.10) |
| `start-workers.sh` asks for a password | Passwordless SSH is missing for that laptop | Repeat step 3.3 |
