# Architecture & Service Dependencies

This document details the system architecture, service dependency graph, network interfaces, and stateful storage initialization for the Robot Shop microservices application.

---

### Service Dependency Diagram

![Service Dependency Diagram](images/dependencyDiagram.png)

---

## 2. Service Specification Matrix

| Service | Runtime / Stack | Container Port | Health Check Path | Dependencies | Key Environment Variables |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`web`** | Nginx 1.27 + HTML5 / AngularJS SPA | `8080` | `/health` | All HTTP services | `CATALOGUE_HOST`, `USER_HOST`, `CART_HOST`, `SHIPPING_HOST`, `PAYMENT_HOST`, `RATINGS_HOST` |
| **`catalogue`** | Node.js 18 (Express) | `8080` | `/health` | `mongodb` | `MONGO_URL` (default: `mongodb://mongodb:27017/catalogue`) |
| **`user`** | Node.js 18 (Express) | `8080` | `/health` | `mongodb`, `redis` | `MONGO_URL` (`.../users`), `REDIS_HOST` (default: `redis`) |
| **`cart`** | Node.js 18 (Express) | `8080` | `/health` | `redis`, `catalogue` | `REDIS_HOST`, `CATALOGUE_HOST` |
| **`shipping`** | Java 8 (Spring Boot 2.3) | `8080` | `/health` | `mysql`, `cart` | `DB_HOST`, `DB_USER` (`shipping`), `DB_PASSWORD` (`secret`), `CART_ENDPOINT` (`cart:8080`, host:port without `http://`) |
| **`ratings`** | PHP 8.2 (Apache + Symfony) | `80` | `/_health` (DB), `/server-status` (Apache) | `mysql`, `catalogue` | `PDO_URL` (`mysql:host=mysql;dbname=ratings;charset=utf8mb4`), `PDO_USER` (`ratings`), `PDO_PASSWORD` (`iloveit`), `CATALOGUE_URL`, `APP_ENV` |
| **`payment`** | Python 3.11 (Flask + uWSGI) | `8080` | `/health` | `rabbitmq`, `cart`, `user` | `AMQP_HOST`, `CART_HOST`, `USER_HOST`, `PAYMENT_GATEWAY` |
| **`dispatch`** | Go 1.22 (Worker) | None | Process liveness | `rabbitmq` | `AMQP_HOST` (default: `rabbitmq`), `DISPATCH_ERROR_PERCENT` |
| **`mongodb`** | MongoDB 5.0 | `27017` | `mongosh --eval "db.adminCommand('ping')"` | None | `MONGO_INITDB_ROOT_USERNAME`, `MONGO_INITDB_ROOT_PASSWORD` (optional) |
| **`mysql`** | MySQL 5.7 | `3306` | `mysqladmin ping` | None | `MYSQL_DATABASE` (`cities`), `MYSQL_USER` (`shipping`), `MYSQL_PASSWORD` (`secret`), `RATINGS_USER`, `RATINGS_PASSWORD` |
| **`redis`** | Redis 7.0 | `6379` | `redis-cli ping` | None | None (standard in-memory cache) |
| **`rabbitmq`** | RabbitMQ 3.12 (Alpine) | `5672` (AMQP), `15672` (UI) | `rabbitmq-diagnostics check_running` | None | `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS` |

---

## 3. Data Tier Seeding & Persistence

| Store | Seeding Trigger | Seed Files | In-Cluster Storage Mount Path | Notes / Gotchas for Kubernetes |
| :--- | :--- | :--- | :--- | :--- |
| **MongoDB** | First container start with empty data directory | `services/mongo/catalogue.js`, `services/mongo/users.js` | `/data/db` | Official mongo image executes `/docker-entrypoint-initdb.d/*.js` only when `/data/db` is completely empty. PVC volume mount must target `/data/db`. Helm caps `--wiredTigerCacheSizeGB 0.25` to stay within container limits. |
| **MySQL** | First container start with empty data directory | `services/mysql/scripts/10-dump.sql.gz` (~16MB compressed cities table), `services/mysql/scripts/20-ratings.sh` | `/data` | **Critical:** `services/mysql/config.sh` changes MySQL datadir in `my.cnf` from `/var/lib/mysql` to `/data`. PVC volume mount **must** target `/data`, not `/var/lib/mysql`. First boot requires ~60s to uncompress and load the SQL dump. Helm passes `--innodb_buffer_pool_size=256M`, `--innodb_log_file_size=64M`, `--max_allowed_packet=64M`, `--performance_schema=OFF` to keep mysqld inside container limits. |
| **Redis** | Ephemeral / Runtime | None (live session store) | `/data` (optional) | Stores active user shopping cart sessions. In Kubernetes, deployed as Deployment or single-replica StatefulSet. |
| **RabbitMQ**| Ephemeral / Runtime | None (queue: `orders`) | `/var/lib/rabbitmq` | Asynchronous communication between `payment` and `dispatch`. |

---

## 4. End-to-End Request Lifecycles

### A. Browsing & Product Catalogue
1. Browser loads `/` → Nginx (`web`) serves static HTML/JS assets.
2. Angular frontend requests `/api/catalogue/products`.
3. Nginx proxies to `catalogue:8080/products`.
4. `catalogue` queries `mongodb:27017` collection `catalogue` and returns product JSON.

### B. Cart Management
1. User adds item → Browser calls `/api/cart/add/:userId/:sku/:qty`.
2. Nginx proxies to `cart:8080/add/:userId/:sku/:qty`.
3. `cart` verifies product price and stock against `catalogue:8080/product/:sku`.
4. `cart` writes cart JSON payload to `redis:6379` under key `cart:<userId>`.

### C. Shipping Calculation
1. Checkout screen calls `/api/shipping/codes` → Nginx proxies to `shipping:8080/codes`.
2. `shipping` executes query `SELECT * FROM cities` on `mysql:3306/cities` via JDBC.
3. User selects destination city → `shipping:8080/calc/:cartId` calculates distance and cost based on geographic coordinates in MySQL.

### D. Payment & Asynchronous Order Dispatch
1. Checkout screen POSTs cart payload to `/api/payment/pay/:userId`.
2. Nginx proxies to `payment:8080/pay/:userId`.
3. `payment` verifies user existence via `user:8080/check/:userId`.
4. `payment` processes transaction and publishes an order event to RabbitMQ queue `orders`.
5. Background worker `dispatch` consumes message from `orders`, processes shipping order asynchronously, and logs completion.
