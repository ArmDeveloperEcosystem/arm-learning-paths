---
title: Secure Redis for remote access
description: Configure Redis authentication and data persistence on your Arm server, then connect through an SSH tunnel without exposing port 6379.
aliases:
    - /learning-paths/servers-and-cloud-computing/redis/single-node_deployment/
weight: 5
layout: learningpathall
---

## Plan the configuration

After installing Redis, configure authentication and data persistence for remote access. 

Keep Redis on the loopback addresses of the server. An SSH tunnel forwards connections from your local machine to Redis without opening port `6379` in the server firewall or cloud security group.

For authentication, you'll disable the built-in `default` user and create two password-protected users. The `admin` account manages Redis, while `appuser` has restricted permissions. Enabling append-only file persistence ensures that your data survives a restart.

Store your custom settings in `/etc/redis/local.conf` and add an `include` directive to `/etc/redis/redis.conf`. This keeps your settings separate from the defaults provided by the Redis package.

## Create the users

Generate a random password for each user and save both passwords in a secure location. You'll need the `appuser` password to connect from your client:

```bash
ADMIN_PW=$(openssl rand -base64 24 | tr -d '/+=')
APP_PW=$(openssl rand -base64 24 | tr -d '/+=')
echo "admin:   $ADMIN_PW"
echo "appuser: $APP_PW"
```

Redis stores passwords as SHA-256 hashes. Generate the hashes and write the user definitions to the access control list (ACL) file, `/etc/redis/users.acl`:

```bash
ADMIN_HASH=$(printf %s "$ADMIN_PW" | sha256sum | cut -d' ' -f1)
APP_HASH=$(printf %s "$APP_PW" | sha256sum | cut -d' ' -f1)
sudo tee /etc/redis/users.acl >/dev/null <<ACL
user default off
user admin on #$ADMIN_HASH ~* &* +@all
user appuser on #$APP_HASH ~* &* +@all -@dangerous
ACL
sudo chown redis:redis /etc/redis/users.acl
sudo chmod 640 /etc/redis/users.acl
```

The `+@all` rule grants access to all Redis commands. For `appuser`, the `-@dangerous` rule removes access to commands such as `CONFIG`, `FLUSHALL`, `KEYS`, and `ACL`. The file permissions restrict access to the password hashes.

## Update the Redis configuration

Configure the listening addresses, data persistence, and ACL file in `local.conf`. Add an `include` directive to `redis.conf` to load these settings:

```bash
sudo tee /etc/redis/local.conf >/dev/null <<CONF
bind 127.0.0.1 -::1
appendonly yes
aclfile /etc/redis/users.acl
CONF
sudo chown redis:redis /etc/redis/local.conf
sudo chmod 640 /etc/redis/local.conf
echo "include /etc/redis/local.conf" | sudo tee -a /etc/redis/redis.conf
```

The `bind` directive limits Redis to loopback connections. The `appendonly yes` directive enables append-only file (AOF) persistence alongside the default snapshot schedule. The `aclfile` directive tells Redis where to find the user definitions.

Restart Redis to apply the configuration changes. Confirm that the service is running and check the listening addresses:

```bash
sudo systemctl restart redis-server
systemctl is-active redis-server
sudo ss -ltn | grep 6379
```

The output is similar to:

```output
active
LISTEN 0      511        127.0.0.1:6379      0.0.0.0:*
LISTEN 0      511            [::1]:6379         [::]:*
```

Check that the local addresses for port `6379` are loopback addresses. If you see the server network address or a wildcard such as `0.0.0.0` in the local address column, check the `bind` directive before continuing.

## Verify authentication on the server

Send a `PING` command without authenticating:

```bash
redis-cli PING
```

Redis rejects the command because you disabled the `default` user. The expected output is:

```output
(error) NOAUTH Authentication required.
```

Authenticate as `appuser` and verify that you can run `PING` but can't run `CONFIG GET`. Use the `REDISCLI_AUTH` environment variable to pass the password to `redis-cli` without including it in the command line:

```bash
export REDISCLI_AUTH="$APP_PW"
redis-cli --user appuser PING
redis-cli --user appuser CONFIG GET bind
```

The expected output is:

```output
PONG
NOPERM User appuser has no permissions to run the 'config|get' command
```

Switch to the `admin` account. Use `CONFIG GET` to verify that AOF persistence is enabled and that Redis listens on the correct addresses:

```bash
export REDISCLI_AUTH="$ADMIN_PW"
redis-cli --user admin CONFIG GET appendonly
redis-cli --user admin CONFIG GET bind
```

The output is similar to:

```output
appendonly
yes
bind
127.0.0.1 -::1
```

{{% notice Note %}}
The password variables are available only in your current terminal session. If you open a new terminal on the server, set `REDISCLI_AUTH` to the saved password for the Redis user that you want to authenticate as.
{{% /notice %}}

## Open an SSH tunnel from your client

Keep your original server session open. In a new terminal on your local machine, replace `<private-key.pem>` with the path to your SSH private key. Replace `<server-public-ip>` with the public IP address of your server.

{{% notice Note %}}
The following example uses `ubuntu` as the SSH username. If you normally sign in to your server with a different username, replace `ubuntu` with that username.
{{% /notice %}}

Open the SSH tunnel:

```bash
ssh -i <private-key.pem> -L 6379:localhost:6379 ubuntu@<server-public-ip>
```

SSH opens a shell on the server and forwards connections from port `6379` on your client to `localhost:6379` on the server.

If SSH reports that the address is already in use, check whether a local Redis service or another tunnel is using port `6379`. Resolve the conflict before continuing.

Keep this SSH session open and run the client commands in a separate local terminal. Keep port `6379` closed on the server firewall.

## What you've accomplished and what's next

You've created the `admin` and `appuser` accounts, enabled AOF persistence, and opened an SSH tunnel to Redis.

Next, you'll connect to Redis with `redis-cli` and work with common Redis data types. You'll verify that your data survives a server restart.
