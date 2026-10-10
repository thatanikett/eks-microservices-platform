# Architecture & Service Dependencies

This document details the system architecture, service dependency graph, network interfaces, and stateful storage initialization for the Robot Shop microservices application.

---

## 1. System Architecture & Dependency Graph

```mermaid
---
config:
  theme: dark
  themeVariables:
    fontSize: 20px
  flowchart:
    nodeSpacing: 80
    rankSpacing: 120
    padding: 24
    curve: basis
---
flowchart TB
    Client(["Browser / Ingress"]) -->|HTTP| Web["web<br/>Nginx + AngularJS"]

    subgraph gateway["Frontend and gateway"]
        Web
    end

    subgraph services["Microservices tier"]
        Catalogue["catalogue<br/>Node"]
        User["user<br/>Node"]
        Cart["cart<br/>Node"]
        Shipping["shipping<br/>Java Spring Boot"]
        Ratings["ratings<br/>PHP Apache"]
        Payment["payment<br/>Python Flask"]
        Dispatch["dispatch<br/>Go worker"]
    end

    subgraph data["Data and messaging tier"]
        MongoDB[("MongoDB")]
        Redis[("Redis")]
        MySQL[("MySQL")]
        subgraph broker["RabbitMQ broker"]
            Queue(["queue: orders"])
        end
    end

    %% 1-6: web reverse proxy routing
    Web -->|"/api/catalogue"| Catalogue
    Web -->|"/api/user"| User
    Web -->|"/api/cart"| Cart
    Web -->|"/api/shipping"| Shipping
    Web -->|"/api/ratings"| Ratings
    Web -->|"/api/payment"| Payment

    %% 7-11: service to service calls (dotted)
    Cart -.->|"validate SKUs"| Catalogue
    Shipping -.->|"Post shipping to cart"| Cart
    Ratings -.->|"validate SKU"| Catalogue
    Payment -.->|"Clear cart"| Cart
    Payment -.->|"Verify user & record order"| User

    %% 12-17: data access
    Catalogue -->|"product catalogue"| MongoDB
    User -->|"registered users"| MongoDB
    User -->|"anonymous ID counter"| Redis
    Cart -->|"active carts"| Redis
    Shipping -->|"shipping lookup"| MySQL
    Ratings -->|"ratings table"| MySQL

    %% 18-19: message flow
    Payment -->|publish| Queue
    Queue -->|deliver| Dispatch

    classDef gateway fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef service fill:#0f172a,stroke:#64748b,stroke-width:1.5px,color:#fff;
    classDef storage fill:#1e1b4b,stroke:#8b5cf6,stroke-width:2px,color:#fff;
    classDef queue fill:#312e81,stroke:#f59e0b,stroke-width:2px,color:#fff;

    class Web gateway;
    class Catalogue,User,Cart,Shipping,Ratings,Payment,Dispatch service;
    class MongoDB,Redis,MySQL storage;
    class Queue queue;

    %% link styles (numbers = order of the arrows above, starting at 0)
    linkStyle 7,8,9,10,11 stroke:#f472b6,stroke-width:3px,stroke-dasharray:2 8;
    linkStyle 12,13,14,15,16,17 stroke:#8b5cf6,stroke-width:2px;
    linkStyle 18,19 stroke:#f59e0b,stroke-width:3px;
```

*Grey solid: web routing. Pink dotted: service-to-service calls. Purple: data access. Amber: message flow.*


---

## 2. Service Specification Matrix

| Service | Runtime / Stack | Container Port | Health Check Path | Dependencies | Key Environment Variables |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`web`** | Nginx 1.27 + HTML5 / AngularJS SPA | `8080` | `/health` | All HTTP services | `CATALOGUE_HOST`, `USER_HOST`, `CART_HOST`, `SHIPPING_HOST`, `PAYMENT_HOST`, `RATINGS_HOST` |
| **`catalogue`** | Node.js 18 (Express) | `8080` | `/health` | `mongodb` | `MONGO_URL` (default: `mongodb://mongodb:27017/catalogue`) |
| **`user`** | Node.js 18 (Express) | `8080` | `/health` | `mongodb`, `redis` | `MONGO_URL` (`.../users`), `REDIS_HOST` (default: `redis`) |
| **`cart`** | Node.js 18 (Express) | `8080` | `/health` | `redis`, `catalogue` | `REDIS_HOST`, `CATALOGUE_HOST` |
| **`shipping`** | Java 8 (Spring Boot 2.3) | `8080` | `/health` | `mysql`, `cart` | `DB_HOST`, `DB_USER` (`shipping`), `DB_PASSWORD` (`secret`), `CART_ENDPOINT` |
| **`ratings`** | PHP 8.2 (Apache + Symfony) | `80` | `/_health` | `mysql`, `catalogue` | `PDO_URL`, `PDO_USER` (`ratings`), `PDO_PASSWORD` (`iloveit`), `CATALOGUE_URL`, `APP_ENV` |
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
| **MongoDB** | First container start with empty data directory | `services/mongo/catalogue.js`, `services/mongo/users.js` | `/data/db` | Official mongo image executes `/docker-entrypoint-initdb.d/*.js` only when `/data/db` is completely empty. PVC volume mount must target `/data/db`. |
| **MySQL** | First container start with empty data directory | `services/mysql/scripts/10-dump.sql.gz` (~16MB compressed cities table), `services/mysql/scripts/20-ratings.sh` | `/data` | **Critical:** `services/mysql/config.sh` changes MySQL datadir in `my.cnf` from `/var/lib/mysql` to `/data`. PVC volume mount **must** target `/data`, not `/var/lib/mysql`. First boot requires ~60s to uncompress and load the SQL dump. |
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
