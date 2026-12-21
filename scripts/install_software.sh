#!/usr/bin/env bash
# Install Java 11, Hadoop 3.3.6, Spark 3.5.10 and NumPy on this laptop.
# Run it on every laptop as the 'hadoop' user. It asks for your password
# once, for sudo.
#
# Safe to run again: software that is already installed in the right
# version is skipped, so it also finishes an installation done by hand.
#
# Usage: bash scripts/install_software.sh

set -euo pipefail

HADOOP_VERSION=3.3.6
SPARK_VERSION=3.5.10
NUMPY_VERSION=1.26.4
JAVA_HOME_DIR=/usr/lib/jvm/java-11-openjdk-amd64
HADOOP_URL="https://archive.apache.org/dist/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz"
SPARK_URL="https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-hadoop3.tgz"
DOWNLOAD_DIR="$HOME/downloads"
ENV_FILE=/etc/profile.d/cluster-env.sh

step() { echo; echo "==> $1"; }
die() { echo "ERROR: $1" >&2; exit 1; }

if [ "$(id -u)" -eq 0 ]; then
    die "run this as the 'hadoop' user, not with sudo. The script calls sudo itself."
fi
if [ "$(id -un)" != hadoop ]; then
    echo "WARNING: you are '$(id -un)', not 'hadoop'. The cluster expects the same user on every laptop."
fi
if ! grep -q 'VERSION_ID="22.04"' /etc/os-release; then
    echo "WARNING: this is not Ubuntu 22.04. The manual is tested on 22.04 only."
fi

step "Installing system packages (Java 11, SSH, Python tools)"
sudo apt-get update -qq
sudo apt-get install -y -qq openjdk-11-jdk openssh-server python3-pip wget git rsync >/dev/null
[ -x "$JAVA_HOME_DIR/bin/java" ] || die "Java 11 was not found in $JAVA_HOME_DIR"

# install_tarball <name> <version> <url> <target dir> <command that prints the version>
install_tarball() {
    local name=$1 version=$2 url=$3 target=$4 version_cmd=$5
    local file="$DOWNLOAD_DIR/$(basename "$url")"

    local current=""
    if [ -x "${version_cmd%% *}" ]; then
        current=$(JAVA_HOME=$JAVA_HOME_DIR $version_cmd 2>&1 || true)
    fi
    if grep -qF "$version" <<<"$current"; then
        echo "$name $version is already installed in $target"
        sudo chown -R "$(id -un):$(id -gn)" "$target"
        return
    fi
    if [ -e "$target" ]; then
        die "$target exists but is not $name $version. Move it away (sudo mv $target $target.old) and run again."
    fi

    mkdir -p "$DOWNLOAD_DIR"
    if [ ! -f "$file" ]; then
        echo "Downloading $url"
        # -c continues a download that was cut off in an earlier run
        wget -c -q --show-progress -O "$file.part" "$url" \
            || die "the download of $(basename "$url") stopped (network problem?). Run the script again; it continues where it stopped."
        mv "$file.part" "$file"
    fi

    echo "Checking the SHA-512 checksum"
    local sums expected actual
    sums=$(wget -q --tries=5 -O - "$url.sha512") \
        || die "could not download $(basename "$url").sha512 (network problem?). Run the script again; the downloaded file is kept."
    # The .sha512 files come in two layouts, so take the 128-digit hash itself
    expected=$(grep -oE '[0-9a-fA-F]{128}' <<<"$sums" | sed -n 1p | tr 'A-F' 'a-f' || true)
    actual=$(sha512sum "$file" | cut -d' ' -f1)
    if [ -z "$expected" ] || [ "$expected" != "$actual" ]; then
        rm -f "$file"
        die "checksum of $(basename "$file") does not match. The file was deleted; run the script again."
    fi

    echo "Unpacking to $target"
    local top
    top=$(tar -tzf "$file" | sed -n 1p | cut -d/ -f1)
    sudo tar -xzf "$file" -C /opt
    sudo mv "/opt/$top" "$target"
    sudo chown -R "$(id -un):$(id -gn)" "$target"
}

step "Installing Hadoop $HADOOP_VERSION"
install_tarball Hadoop "$HADOOP_VERSION" "$HADOOP_URL" /opt/hadoop "/opt/hadoop/bin/hadoop version"

step "Installing Spark $SPARK_VERSION"
install_tarball Spark "$SPARK_VERSION" "$SPARK_URL" /opt/spark "/opt/spark/bin/spark-submit --version"

step "Installing NumPy $NUMPY_VERSION for Python 3"
if python3 -c "import numpy, sys; sys.exit(numpy.__version__ != '$NUMPY_VERSION')" 2>/dev/null; then
    echo "NumPy $NUMPY_VERSION is already installed"
else
    python3 -m pip install --user -q "numpy==$NUMPY_VERSION"
fi

step "Setting environment variables in $ENV_FILE"
sudo tee "$ENV_FILE" >/dev/null <<EOF
# Written by scripts/install_software.sh (spark-als-movie-recommender)
export JAVA_HOME=$JAVA_HOME_DIR
export HADOOP_HOME=/opt/hadoop
export HADOOP_CONF_DIR=/opt/hadoop/etc/hadoop
export SPARK_HOME=/opt/spark
export PYSPARK_PYTHON=python3
export PATH=\$PATH:/opt/hadoop/bin:/opt/hadoop/sbin:/opt/spark/bin
EOF
if ! grep -qF "$ENV_FILE" "$HOME/.bashrc"; then
    # New terminals do not read /etc/profile.d until the next login
    echo "[ -f $ENV_FILE ] && . $ENV_FILE" >>"$HOME/.bashrc"
fi
# shellcheck source=/dev/null
. "$ENV_FILE"

step "Installed versions"
java -version 2>&1 | sed -n 1p
hadoop version 2>&1 | sed -n 1p
spark_banner=$(spark-submit --version 2>&1 || true)
grep -o "version $SPARK_VERSION" <<<"$spark_banner" | sed -n 1p | sed 's/^/Spark /'
python3 -c "import numpy; print('NumPy', numpy.__version__)"

echo
echo "Done. Open a new terminal (or run: source $ENV_FILE) before the next step."
