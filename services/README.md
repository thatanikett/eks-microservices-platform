
# Robot Shop Microservices

Stan's Robot Shop is a sample polyglot microservice application designed for cloud-native orchestration (Kubernetes / AWS EKS) and observability testing. It consists of multiple independent microservices running on diverse runtimes with dedicated data stores and an asynchronous messaging queue.

## Origin & Licensing

### Upstream Source

This codebase is derived from the open-source sample application:
- **Upstream Repository:** [instana/robot-shop](https://github.com/instana/robot-shop)
- **Original Purpose:** Built by Instana as a sandbox environment to demonstrate containerized application monitoring, distributed tracing, and APM capabilities.
### License & Fair Use
- The original project is licensed under the [`Apache License 2.0`](/eks-microservices-platform/LICENSE).
- In accordance with Apache 2.0 terms, this code is freely used, reproduced, modified, and redistributed for development and architectural testing while preserving all original copyright and license notices.
- This repository focuses on modern cloud infrastructure, Kubernetes workload architecture (Deployments, StatefulSets, Services, Ingress), Helm chart engineering, and GitOps delivery on AWS EKS—using Robot Shop as a real-world, polyglot stateful workload.

---

## 1. System Architecture & Topology

### Service Dependency Diagram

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

*Grey solid: web routing,  Pink dotted: service-to-service calls,  Purple: data access,  Amber: message flow.*


### Asynchronous Order Processing Flow
```mermaid
sequenceDiagram
    autonumber
    actor User as Customer (Browser)
    participant Payment as payment (Python)
    participant Rabbit as RabbitMQ (Queue: 'orders')
    participant Dispatch as dispatch (Go Worker)

    User->>Payment: POST /api/payment/pay/{user} (Cart JSON)
    Note over Payment: Validates user & charges cart
    Payment->>Rabbit: AMQP BasicPublish to exchange 'robot-shop'<br/>(routing_key: 'orders', body: order JSON)
    Payment-->>User: 200 OK {"orderid": "uuid"} (Immediate response)
    
    Note over Rabbit,Dispatch: Asynchronous Hand-off
    Rabbit->>Dispatch: AMQP Consume message from queue 'orders'
    Note over Dispatch: Decodes order, calculates shipping dispatch,<br/>and logs order fulfillment

```


---

## 2. Service Specification Matrix

| Service | Runtime / Stack | Container Port | Health Path | Dependencies | Key Environment Variables |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`web`** | Nginx 1.27 + AngularJS SPA | `8080` | `/health` | All HTTP services | `CATALOGUE_HOST`, `USER_HOST`, `CART_HOST`, `SHIPPING_HOST`, `PAYMENT_HOST`, `RATINGS_HOST` |
| **`catalogue`** | Node.js 18 (Express) | `8080` | `/health` | MongoDB | `MONGO_URL` (default: `mongodb://mongodb:27017/catalogue`) |
| **`user`** | Node.js 18 (Express) | `8080` | `/health` | MongoDB, Redis | `MONGO_URL` (`.../users`), `REDIS_HOST` (default: `redis`) |
| **`cart`** | Node.js 18 (Express) | `8080` | `/health` | Redis, Catalogue | `REDIS_HOST`, `CATALOGUE_HOST` |
| **`shipping`** | Java 8 (Spring Boot 2.3) | `8080` | `/health` | MySQL, Cart | `DB_HOST`, `DB_USER` (`shipping`), `DB_PASSWORD` (`secret`), `CART_ENDPOINT` |
| **`ratings`** | PHP 8.2 (Apache + Symfony) | `80` | `/_health` | MySQL, Catalogue | `PDO_URL`, `PDO_USER` (`ratings`), `PDO_PASSWORD` (`iloveit`), `CATALOGUE_URL`, `APP_ENV` |
| **`payment`** | Python 3.11 (Flask + uWSGI) | `8080` | `/health` | RabbitMQ, Cart, User | `AMQP_HOST`, `CART_HOST`, `USER_HOST`, `PAYMENT_GATEWAY` |
| **`dispatch`** | Go 1.22 (Worker) | None | Process liveness | RabbitMQ | `AMQP_HOST` (default: `rabbitmq`), `DISPATCH_ERROR_PERCENT` |
| **`mongodb`** | MongoDB 5.0 | `27017` | `mongosh ping` | None | `MONGO_INITDB_ROOT_USERNAME`, `MONGO_INITDB_ROOT_PASSWORD` (optional) |
| **`mysql`** | MySQL 5.7 | `3306` | `mysqladmin ping` | None | `MYSQL_DATABASE` (`cities`), `MYSQL_USER` (`shipping`), `MYSQL_PASSWORD` (`secret`), `RATINGS_USER`, `RATINGS_PASSWORD` |
| **`redis`** | Redis 7.0 | `6379` | `redis-cli ping` | None | None (in-memory key-value cache/counter) |
| **`rabbitmq`** | RabbitMQ 3.12 (Alpine) | `5672` (AMQP)<br/>`15672` (UI) | `rabbitmq-diagnostics check_running` | None | `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS` |

---

## 3. Data Tier Persistence & Initialization

| Store | Seeding Mechanism | Seed Source Files | In-Cluster Mount Path | Storage Requirements / Notes |
| :--- | :--- | :--- | :--- | :--- |
| **MongoDB** | First container boot on empty directory | `services/mongo/catalogue.js`<br/>`services/mongo/users.js` | `/data/db` | Official mongo entrypoint executes scripts in `/docker-entrypoint-initdb.d/` only if `/data/db` is empty. Kubernetes PVC mount must target `/data/db`. |
| **MySQL** | First container boot on empty directory | `services/mysql/scripts/10-dump.sql.gz`<br/>`services/mysql/scripts/20-ratings.sh` | `/data` | **Important:** Custom configuration changes `datadir` in `my.cnf` from `/var/lib/mysql` to `/data`. PVC volume mount **must** target `/data`. First boot requires ~60s to decompress and import the SQL dump. |
| **Redis** | Ephemeral / Runtime | None | `/data` (optional) | Holds active cart sessions (`cart:*`) and an atomic anonymous ID counter (`anonymous-counter`). Can run stateless or backed by PVC for cart durability across restarts. |
| **RabbitMQ** | Ephemeral / Runtime | None (queue: `orders`, exchange: `robot-shop`) | `/var/lib/rabbitmq` | Direct exchange decoupling asynchronous order hand-off between `payment` and worker `dispatch`. |

---

## 4. End-to-End Request Lifecycles

### A. Product Catalogue Browsing
1. Client requests `/` &rarr; Nginx (`web`) serves static HTML/JS assets.
2. AngularJS frontend calls `/api/catalogue/products`.
3. Nginx proxies to `catalogue:8080/products`.
4. `catalogue` queries `mongodb:27017` collection `catalogue` and returns product items.

### B. Shopping Cart Lifecycle
1. User adds item &rarr; Browser calls `/api/cart/add/:userId/:sku/:qty`.
2. Nginx proxies to `cart:8080/add/:userId/:sku/:qty`.
3. `cart` verifies SKU and unit price via `catalogue:8080/product/:sku`.
4. `cart` persists cart state in `redis:6379` under key `cart:<userId>`.

### C. Shipping Calculation & Confirmation
1. Checkout screen calls `/api/shipping/codes` &rarr; proxies to `shipping:8080/codes`.
2. User searches a destination city &rarr; `shipping` queries MySQL `cities` table via JDBC.
3. User selects city &rarr; Browser calls `/api/shipping/calc/:cityId`. `shipping` computes distance coordinates and shipping rate.
4. User confirms destination &rarr; Browser sends `POST /api/shipping/confirm/:cartId`.
5. `shipping` posts rate and city to `cart:8080/shipping/:cartId`, appending shipping line items to the cart in Redis.

### D. Checkout, Payment & Asynchronous Order Dispatch
1. Checkout screen submits `POST /api/payment/pay/:userId` with cart payload.
2. Nginx proxies to `payment:8080/pay/:userId`.
3. `payment` queries `user:8080/check/:userId` to verify user authentication status.
4. `payment` simulates charge with external payment gateway.
5. `payment` publishes order event payload to RabbitMQ exchange `robot-shop` with routing key `orders`.
6. If the user is registered, `payment` posts order summary to `user:8080/order/:userId` to save in MongoDB order history.
7. `payment` clears the user's active cart via `DELETE http://cart:8080/cart/:userId`.
8. Background worker `dispatch` consumes order message from RabbitMQ queue `orders`, parses payload, logs dispatch fulfillment, and finishes the order lifecycle.

---

## 5. Local Development & Deployment

### Quick Start with Docker Compose
```bash
# Build all images locally
docker compose build

# Start core services and databases
docker compose up -d

# Start load generator (optional)
docker compose -f docker-compose.yaml -f docker-compose-load.yaml up -d
```

## Modernization & Codebase Upgrades

The original upstream repository had accumulated deprecated base images, broken dependencies, unpinned toolchains, proprietary agent dependencies, and SPA routing issues. We modernized the application code, build configurations, and Dockerfiles to run reliably in modern local and container orchestration environments:

### 1. Base Image Modernization & Toolchains

| Service | Upstream / Legacy | Modernized Target | Rationale & Changes |
| :--- | :--- | :--- | :--- |
| **`catalogue`** | Node 10 / 14 (EOL) | `node:18-alpine` | Upgraded Node.js runtime and dependencies for LTS compatibility and reduced image footprint. |
| **`user`** | Node 10 / 14 (EOL) | `node:18-alpine` | Updated dependencies and migrated to Alpine runtime. |
| **`cart`** | Node 10 / 14 (EOL) | `node:18-alpine` | Modernized Express runtime; verified Redis client compatibility. |
| **`shipping`** | OpenJDK 8 / Alpine (broken repos) | Multi-stage: `maven:3.9-eclipse-temurin-8` &rarr; `eclipse-temurin:8-jre-alpine` | Resolves retired Java 8 Alpine package repositories using Temurin LTS images and multi-stage build. |
| **`payment`** | Python 3.7 / 3.8 | `python:3.11-slim` | Upgraded to modern Python 3.11 with compiler tools for uWSGI wheel compilation; updated dependencies. |
| **`ratings`** | PHP 7.x Apache | `php:8.2-apache` + `composer:latest` | Modernized Symfony framework dependencies and PHP runtime with `pdo_mysql` and `opcache`. |
| **`dispatch`** | Go 1.13+ standalone binary | Multi-stage: `golang:alpine` &rarr; `alpine:latest` | Implemented multi-stage compile with `go mod tidy` and static `CGO_ENABLED=0` binary build. |
| **`web`** | Nginx 1.19 + proprietary Instana module | `nginx:1.27-alpine` | Decoupled from mandatory Instana download keys; updated to stable Nginx 1.27 Alpine. |

### 2. Decoupling Proprietary Tracing Dependencies

- **Upstream Bottleneck:** Upstream `web` required a valid `INSTANA_AGENT_KEY` during docker build to download binary tracing modules from external repositories, preventing builds from completing cleanly without an active commercial subscription.
- **Fix:** Stripped mandatory build-time agent key dependencies in `web`, updated `entrypoint.sh` to safely mount and handle EUM templates (`eum.html`), and configured services to run independently without failing when APM collectors are absent.

### 3. Frontend SPA Routing Resolution

- **Issue:** Refreshing deep routes (e.g., `/cart`, `/shipping`, `/payment`) directly in the browser returned HTTP `404 Not Found` because Nginx was only configured for static file lookups without client-side routing fallback.
- **Fix:** Added `try_files $uri $uri/ /index.html;` in Nginx (`default.conf.template`), ensuring all HTML5 / AngularJS history routes are cleanly served by the SPA router upon browser reload.

### 4. Application Logic & Bug Fixes

- **Issue A1 (HTTP 500 Route Handler Exception in `user`):** Fixed handler method error in `services/user/server.js` (`res.send(500).send(e)` &rarr; `res.status(500).send(e)`).
- **Service Dependency Graph Alignments:** Corrected shipping rate injection workflow (`shipping` directly updating `cart` via HTTP POST instead of read-only lookup) and cart cleanup on checkout (`payment` issuing HTTP DELETE to `cart`).

