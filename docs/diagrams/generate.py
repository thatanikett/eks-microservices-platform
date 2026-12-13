"""Generate the 4 level-by-level architecture PNGs for the root README.

Run with:
    python3 docs/diagrams/generate.py
Requires:
    pip install diagrams  (and system Graphviz `dot`)
"""

from pathlib import Path

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import EC2, ECR, EKS
from diagrams.aws.general import Users
from diagrams.aws.management import CloudwatchLogs
from diagrams.aws.network import ALB, InternetGateway, NATGateway
from diagrams.aws.security import IAM
from diagrams.aws.storage import EBS
from diagrams.k8s.clusterconfig import HPA
from diagrams.k8s.compute import Deployment, StatefulSet
from diagrams.k8s.ecosystem import Helm
from diagrams.k8s.network import Ingress, Service
from diagrams.k8s.storage import PVC
from diagrams.onprem.ci import GithubActions
from diagrams.onprem.database import MongoDB, MySQL
from diagrams.onprem.gitops import ArgoCD
from diagrams.onprem.iac import Terraform
from diagrams.onprem.inmemory import Redis
from diagrams.onprem.monitoring import Grafana, Prometheus
from diagrams.onprem.network import Nginx
from diagrams.onprem.queue import RabbitMQ
from diagrams.onprem.security import Trivy
from diagrams.onprem.vcs import Git, Github
from diagrams.programming.framework import Spring
from diagrams.programming.language import Go, Nodejs, Php, Python

OUT_DIR = Path(__file__).resolve().parent.parent / "images"

BASE_GRAPH_ATTR = {
    "bgcolor": "white",
    "dpi": "200",
    "pad": "0.35",
    "nodesep": "0.55",
    "ranksep": "0.85",
    "splines": "spline",
    "fontname": "DejaVu Sans",
    "fontsize": "15",
    "fontcolor": "#0f172a",
    "labelloc": "t",
}

BASE_NODE_ATTR = {
    "fontname": "DejaVu Sans",
    "fontsize": "10",
    "fontcolor": "#0f172a",
}

BASE_EDGE_ATTR = {
    "fontname": "DejaVu Sans",
    "fontsize": "9",
    "fontcolor": "#334155",
    "color": "#475569",
}


def cluster_style(bgcolor: str, border: str) -> dict[str, str]:
    return {
        "style": "rounded,filled",
        "bgcolor": bgcolor,
        "fillcolor": bgcolor,
        "pencolor": border,
        "color": border,
        "penwidth": "1.5",
        "fontname": "DejaVu Sans",
        "fontsize": "11",
        "fontcolor": "#0f172a",
        "margin": "20",
    }


def build_level1() -> None:
    out = str(OUT_DIR / "level1-aws-eks-network")
    with Diagram(
        "Level 1: AWS Network & EKS Compute Boundary",
        filename=out,
        outformat="png",
        show=False,
        direction="LR",
        graph_attr={**BASE_GRAPH_ATTR, "ranksep": "0.95", "nodesep": "0.60"},
        node_attr=BASE_NODE_ATTR,
        edge_attr=BASE_EDGE_ATTR,
    ):
        client = Users("Browser /\nOperator")

        with Cluster("AWS VPC 10.0.0.0/16 (3 Availability Zones)", graph_attr={**cluster_style("#f8fafc", "#64748b"), "labeljust": "r"}):
            with Cluster("Public Subnets (3 AZs, ELB Tagged)", graph_attr=cluster_style("#eff6ff", "#3b82f6")):
                igw = InternetGateway("Internet\nGateway")
                alb = ALB("Application Load Balancer\n(internet-facing, IP mode)")
                nat = NATGateway("Single NAT Gateway\n(AZ 0 + EIP)")

            with Cluster("Private Subnets (3 AZs, internal-ELB Tagged)", graph_attr=cluster_style("#ecfdf5", "#10b981")):
                eks = EKS("EKS Control Plane\nv1.36 (Public + Private)")
                nodes = EC2("AL2023 x86_64 Nodes\n4x t3.medium, maxPods 110\nIMDSv2 required")
                ebs = EBS("EBS gp3 Volumes\nWaitForFirstConsumer\n(AZ-pinned)")

        with Cluster("AWS Managed Services", graph_attr=cluster_style("#fffbeb", "#f59e0b")):
            cw = CloudwatchLogs("CloudWatch Logs\n7-day retention")
            ecr = ECR("Amazon ECR\n12 Immutable Repos")
            iam = IAM("IAM OIDC Providers\nEKS IRSA + GitHub OIDC")

        client >> Edge(label="HTTP :80") >> igw >> alb
        client >> Edge(style="dashed", label="kubectl (API CIDR)") >> eks
        alb >> Edge(label="Pod ENI :8080") >> nodes

        # Keep IGW left of ALB and NAT aligned without flipping public subnet order
        nodes >> Edge(label="Outbound traffic") >> nat
        nat >> Edge(constraint="false", label="Egress") >> igw
        nat << Edge(style="dashed", label="Image pull via NAT") << ecr

        eks >> Edge(label="API & audit logs") >> cw
        nodes >> Edge(label="CSI attach / mount") >> ebs
        nodes >> Edge(style="dashed", label="Node role & IRSA") >> iam


def build_level2() -> None:
    out = str(OUT_DIR / "level2-k8s-platform")
    with Diagram(
        "Level 2: Kubernetes Namespaces, Add-ons & Ownership",
        filename=out,
        outformat="png",
        show=False,
        direction="LR",
        graph_attr={**BASE_GRAPH_ATTR, "ranksep": "0.95", "nodesep": "0.55"},
        node_attr=BASE_NODE_ATTR,
        edge_attr=BASE_EDGE_ATTR,
    ):
        with Cluster("External Control Sources", graph_attr=cluster_style("#fffbeb", "#f59e0b")):
            tf = Terraform("Terraform\n(addons/ root)")
            gh = Github("Private GitHub Repo\n(helm/ & gitops/)")

        with Cluster("EKS Cluster v1.36", graph_attr=cluster_style("#f8fafc", "#64748b")):
            with Cluster("Namespace: kube-system (Terraform-owned)", graph_attr=cluster_style("#eff6ff", "#3b82f6")):
                albc = Deployment("aws-load-balancer-\ncontroller (2x, PDB, IRSA)")
                csi = Deployment("aws-ebs-csi-\ndriver (IRSA)")
                ms = Deployment("metrics-server\n(2x, PDB)")
                cni = Service("vpc-cni\n(Prefix Delegation)")

            with Cluster("Namespace: argocd", graph_attr=cluster_style("#fff7ed", "#ea580c")):
                argo = ArgoCD("Argo CD App-of-Apps\n(60s poll, SSH Deploy Key)")

            with Cluster("Namespace: robotshop (Argo-owned)", graph_attr=cluster_style("#ecfdf5", "#10b981")):
                ing = Ingress("ALB Ingress\n(30s drain delay)")
                hpa = HPA("HPA v2 (2-5)\nweb, cart, catalogue")
                app = Deployment("8 Stateless Services\nPDB min 1, Zone Spread")
                sts = StatefulSet("4 StatefulSets\nmongo, mysql, redis, rmq")
                pvc = PVC("4 gp3 PVCs\n(13 GiB total)")

            with Cluster("Namespace: monitoring (Argo-owned)", graph_attr=cluster_style("#fdf2f8", "#ec4899")):
                prom = Prometheus("Prometheus (12h/2GB)\n+ Alertmanager (2 Rules)")
                graf = Grafana("Grafana\n(Port-Forward :3000)")

        tf >> Edge(style="dashed", label="Manages") >> [albc, ms, argo]
        gh >> Edge(label="Read-only SSH") >> argo

        argo >> Edge(color="#d97706", label="Sync & selfHeal") >> app
        argo >> Edge(color="#d97706", label="Sync") >> sts
        argo >> Edge(color="#d97706", label="Multi-source OCI+Git") >> prom

        albc >> Edge(style="dashed", label="Reconciles ALB") >> ing
        ing >> Edge(label=":8080") >> app
        ms >> Edge(style="dashed", label="CPU metrics") >> hpa >> Edge(style="dashed", label="Scales") >> app
        cni >> Edge(style="dotted", label="/28 IPs") >> app
        app >> sts >> pvc
        csi >> Edge(style="dashed", label="Provisions EBS") >> pvc
        prom >> Edge(style="dotted", label="Scrapes") >> app
        prom >> graf


def build_level3() -> None:
    out = str(OUT_DIR / "level3-cicd-gitops")
    with Diagram(
        "Level 3: CI/CD & GitOps Delivery Flow",
        filename=out,
        outformat="png",
        show=False,
        direction="LR",
        graph_attr={**BASE_GRAPH_ATTR, "ranksep": "0.75", "nodesep": "0.60"},
        node_attr=BASE_NODE_ATTR,
        edge_attr=BASE_EDGE_ATTR,
    ):
        dev = Git("1. Developer Push\nservices/** or PR")

        with Cluster("GitHub Actions CI", graph_attr=cluster_style("#eff6ff", "#3b82f6")):
            pr_ci = Helm("PR Validation\nchart-ci.yml &\nterraform-ci.yml")
            gha = GithubActions("2. Path Matrix Build\ndorny/paths-filter\nBuildx linux/amd64")

        with Cluster("AWS Identity & Registry", graph_attr=cluster_style("#fffbeb", "#f59e0b")):
            iam = IAM("3. OIDC STS Auth\nrobotshop-dev-gha-ecr-push")
            ecr = ECR("4. Amazon ECR\nPush sha-<7> tag")

        with Cluster("Security & GitOps Tag Bump", graph_attr=cluster_style("#f5f3ff", "#8b5cf6")):
            trivy = Trivy("5. Trivy Scan\nHIGH/CRITICAL\n(exit-code: 0)")
            bump = Github("6. Tag Bump Commit\nhelm/values-dev.yaml\nyq + [skip ci]")

        with Cluster("EKS GitOps Reconciliation", graph_attr=cluster_style("#ecfdf5", "#10b981")):
            argo = ArgoCD("7. Argo CD Poll (60s)\nRead-only SSH Key")
            eks = EKS("8. EKS Rolling Rollout\nPDB min 1, preStop sleep\nALB 30s drain")

        dev >> Edge(style="dashed", label="Pull Request") >> pr_ci
        dev >> Edge(label="Push to main") >> gha
        gha >> Edge(label="OIDC AssumeRole") >> iam >> Edge(label="STS creds") >> ecr
        gha >> Edge(style="dashed", label="Push sha-<7>") >> ecr
        ecr >> Edge(label="Scan image") >> trivy >> Edge(label="Update tag") >> bump
        bump >> Edge(label="60s poll") >> argo >> Edge(label="Sync Helm") >> eks


def build_level4() -> None:
    out = str(OUT_DIR / "level4-microservices-data")
    with Diagram(
        "Level 4: Application Microservices & Stateful Data Tier",
        filename=out,
        outformat="png",
        show=False,
        direction="TB",
        graph_attr={**BASE_GRAPH_ATTR, "nodesep": "0.85", "ranksep": "1.05"},
        node_attr=BASE_NODE_ATTR,
        edge_attr=BASE_EDGE_ATTR,
    ):
        alb = ALB("ALB Ingress :80\n(target-type: ip)")
        web = Nginx("web (Nginx 1.27 + AngularJS)\n:8080 | HPA 2-5 | preStop 15s")

        with Cluster("Stateless Microservices (Deployments + PDB + Zone Spread)", graph_attr=cluster_style("#ecfdf5", "#10b981")):
            with Cluster("Checkout & Ratings APIs", graph_attr=cluster_style("#d1fae5", "#059669")):
                ratings = Php("ratings (PHP 8.2)\n:80 | 2x")
                shipping = Spring("shipping (Java 8 Spring)\n:8080 | 2x | -Xmx768m")
                payment = Python("payment (Python 3.11)\n:8080 | 2x")

            with Cluster("Core Catalog, User & Cart APIs", graph_attr=cluster_style("#d1fae5", "#059669")):
                catalogue = Nodejs("catalogue (Node 18)\n:8080 | HPA 2-5")
                cart = Nodejs("cart (Node 18)\n:8080 | HPA 2-5")
                user = Nodejs("user (Node 18)\n:8080 | 2x")

        with Cluster("Stateful Data & Messaging Tier (StatefulSets + gp3 PVCs)", graph_attr=cluster_style("#f5f3ff", "#8b5cf6")):
            mysql = MySQL("mysql :3306\n5Gi gp3 /data")
            mongo = MongoDB("mongodb :27017\n5Gi gp3 /data/db")
            redis = Redis("redis :6379\n1Gi gp3 /data (AOF)")
            rmq = RabbitMQ("rabbitmq :5672\n2Gi gp3 /var/lib/rabbitmq")

        with Cluster("Async Order Consumer", graph_attr=cluster_style("#ecfdf5", "#10b981")):
            dispatch = Go("dispatch (Go 1.22)\n2x Worker | No Service")

        alb >> web
        web >> Edge(label="/api/ratings") >> ratings
        web >> Edge(label="/api/shipping") >> shipping
        web >> Edge(label="/api/payment") >> payment
        web >> Edge(label="/api/catalogue") >> catalogue
        web >> Edge(label="/api/cart") >> cart
        web >> Edge(label="/api/user") >> user

        ratings >> Edge(style="dashed", color="#0f766e", label="SKU") >> catalogue
        shipping >> Edge(style="dashed", color="#0f766e", label="POST rate") >> cart
        payment >> Edge(style="dashed", color="#0f766e", label="Clear cart") >> cart
        payment >> Edge(style="dashed", color="#0f766e", label="Verify / order") >> user
        cart >> Edge(style="dashed", color="#0f766e", constraint="false", label="SKU check") >> catalogue

        [ratings, shipping] >> mysql
        [catalogue, user] >> mongo
        [cart, user] >> redis
        payment >> Edge(color="#d97706", label="AMQP publish") >> rmq
        rmq >> Edge(color="#d97706", label="Consume orders") >> dispatch


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_level1()
    build_level2()
    build_level3()
    build_level4()
    print(f"Generated 4 PNG diagrams in {OUT_DIR}")
