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
