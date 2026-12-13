"""Generate the teammate zero-knowledge study & presentation guide PDF.

Run with:
    python3 docs/guides/build_study_guide.py
Requires:
    pip install weasyprint
"""

from pathlib import Path
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent.parent.parent
IMG_DIR = ROOT / "docs" / "images"
OUT_PDF = ROOT / "docs" / "teammate-study-guide.pdf"


def img_uri(filename: str) -> str:
    return (IMG_DIR / filename).resolve().as_uri()


HTML_DOC = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>eks-microservices-platform — Teammate Study &amp; Presentation Guide</title>
<style>
  @page {{
    size: A4;
    margin: 13.5mm 13mm 14mm 13mm;
    @top-left {{
      content: "eks-microservices-platform  |  Teammate Study & Presentation Guide";
      font-family: "Inter", "DejaVu Sans", sans-serif;
      font-size: 7.3pt;
      color: #64748b;
      padding-bottom: 4pt;
    }}
    @top-right {{
      content: "Phase 10 Baseline (AWS EKS + Helm + GitOps)";
      font-family: "Inter", "DejaVu Sans", sans-serif;
      font-size: 7.3pt;
      color: #64748b;
      padding-bottom: 4pt;
    }}
    @bottom-left {{
      content: "Zero-prerequisite onboarding & group presentation playbook";
      font-family: "Inter", "DejaVu Sans", sans-serif;
      font-size: 7.3pt;
      color: #64748b;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: "Inter", "DejaVu Sans", sans-serif;
      font-size: 7.3pt;
      font-weight: 600;
      color: #334155;
    }}
  }}

  @page :first {{
    margin-top: 11mm;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
  }}

  * {{
    box-sizing: border-box;
  }}

  body {{
    font-family: "Inter", "DejaVu Sans", sans-serif;
    font-size: 8.9pt;
    line-height: 1.42;
    color: #1e293b;
    margin: 0;
  }}

  code {{
    font-family: "JetBrainsMono Nerd Font", "DejaVu Sans Mono", monospace;
    font-size: 7.7pt;
    background: #f1f5f9;
    color: #0f172a;
    padding: 0.8pt 3pt;
    border-radius: 2.5pt;
    border: 0.4pt solid #e2e8f0;
  }}

  .hero {{
    background: #0f172a;
    color: #f8fafc;
    border-radius: 7pt;
    padding: 14pt 16pt 12pt 16pt;
    margin-bottom: 9pt;
    border-left: 5pt solid #38bdf8;
  }}

  .hero-kicker {{
    font-size: 7.6pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #38bdf8;
    margin-bottom: 4pt;
  }}

  .hero h1 {{
    font-size: 18pt;
    line-height: 1.15;
    margin: 0 0 5pt 0;
    color: #ffffff;
    font-weight: 700;
  }}

  .hero-sub {{
    font-size: 9.2pt;
    color: #cbd5e1;
    margin: 0 0 10pt 0;
  }}

  .stats-row {{
    display: flex;
    gap: 7pt;
  }}

  .stat-pill {{
    flex: 1;
    background: #1e293b;
    border: 0.7pt solid #334155;
    border-radius: 5pt;
    padding: 5pt 7pt;
  }}

  .stat-val {{
    font-size: 10.2pt;
    font-weight: 700;
    color: #38bdf8;
    display: block;
  }}

  .stat-lbl {{
    font-size: 7pt;
    color: #cbd5e1;
  }}

  h2 {{
    font-size: 12.2pt;
    font-weight: 700;
    color: #0f172a;
    margin: 8pt 0 5pt 0;
    padding-bottom: 2.5pt;
    border-bottom: 1.4pt solid #0f172a;
    break-after: avoid;
  }}

  h3 {{
    font-size: 9.8pt;
    font-weight: 700;
    color: #0f172a;
    margin: 8pt 0 4pt 0;
    break-after: avoid;
  }}

  p {{
    margin: 0 0 5pt 0;
  }}

  ul, ol {{
    margin: 0 0 4pt 0;
    padding-left: 14pt;
  }}

  li {{
    margin-bottom: 2.2pt;
  }}

  .page-break {{
    break-before: page;
  }}

  .callout {{
    border-radius: 5.5pt;
    padding: 6.5pt 9pt;
    margin: 5pt 0 6pt 0;
    break-inside: avoid;
  }}

  .callout-blue {{
    background: #eff6ff;
    border: 0.7pt solid #bfdbfe;
    border-left: 3.5pt solid #2563eb;
  }}

  .callout-green {{
    background: #ecfdf5;
    border: 0.7pt solid #a7f3d0;
    border-left: 3.5pt solid #059669;
  }}

  .callout-amber {{
    background: #fffbeb;
    border: 0.7pt solid #fde68a;
    border-left: 3.5pt solid #d97706;
  }}

  .callout-title {{
    font-size: 8.1pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 2pt;
    color: #0f172a;
  }}

  .grid-2 {{
    display: flex;
    gap: 8pt;
    margin-bottom: 5pt;
  }}

  .col {{
    flex: 1;
  }}

  .card {{
    background: #f8fafc;
    border: 0.7pt solid #cbd5e1;
    border-radius: 5.5pt;
    padding: 6.5pt 8pt;
    margin-bottom: 5pt;
    font-size: 8.45pt;
    line-height: 1.38;
    break-inside: avoid;
  }}

  .card-title {{
    font-size: 8.9pt;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 3pt;
  }}

  .badge {{
    display: inline-block;
    font-size: 6.9pt;
    font-weight: 700;
    padding: 1.2pt 4.5pt;
    border-radius: 3pt;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-right: 4pt;
  }}

  .badge-blue {{ background: #dbeafe; color: #1e40af; }}
  .badge-green {{ background: #d1fae5; color: #065f46; }}
  .badge-amber {{ background: #fef3c7; color: #92400e; }}
  .badge-slate {{ background: #e2e8f0; color: #334155; }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 4pt 0 6pt 0;
    font-size: 8pt;
    line-height: 1.34;
  }}

  th {{
    background: #0f172a;
    color: #f8fafc;
    text-align: left;
    padding: 4.5pt 5.5pt;
    font-weight: 600;
  }}

  td {{
    padding: 3.4pt 5.5pt;
    border-bottom: 0.5pt solid #e2e8f0;
    vertical-align: top;
  }}

  tr {{
    break-inside: avoid;
  }}

  tr:nth-child(even) td {{
    background: #f8fafc;
  }}

  .diagram-box {{
    border: 0.8pt solid #cbd5e1;
    border-radius: 6pt;
    padding: 5pt 6pt;
    background: #ffffff;
    margin: 4pt 0 6pt 0;
    text-align: center;
    break-inside: avoid;
  }}

  .diagram-box img {{
    max-width: 100%;
    max-height: 100mm;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    margin: 0 auto;
  }}

  .diagram-wide img {{
    max-height: 66mm;
  }}

  .diagram-caption {{
    font-size: 7.5pt;
    color: #475569;
    margin-top: 3pt;
    text-align: left;
  }}

  .toc-grid {{
    display: flex;
    gap: 8pt;
  }}

  .toc-box {{
    flex: 1;
    background: #f8fafc;
    border: 0.7pt solid #cbd5e1;
    border-radius: 5.5pt;
    padding: 6pt 8pt;
    font-size: 8.2pt;
    line-height: 1.38;
  }}

  .qa-item {{
    border: 0.7pt solid #cbd5e1;
    border-left: 3pt solid #0f172a;
    border-radius: 5pt;
    padding: 5.5pt 8pt;
    margin-bottom: 5pt;
    background: #ffffff;
    font-size: 8.5pt;
    line-height: 1.38;
    break-inside: avoid;
  }}

  .qa-q {{
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 2pt;
  }}

  .qa-a {{
    color: #334155;
    margin: 0;
  }}

  .speaker-card {{
    border: 0.8pt solid #cbd5e1;
    border-top: 3pt solid #2563eb;
    border-radius: 6pt;
    padding: 7pt 9pt;
    margin-bottom: 7pt;
    background: #f8fafc;
    font-size: 8.7pt;
    line-height: 1.42;
    break-inside: avoid;
  }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER & BIG PICTURE ==================== -->
<div class="hero">
  <div class="hero-kicker">Teammate Onboarding &amp; Presentation Playbook</div>
  <h1>eks-microservices-platform</h1>
  <p class="hero-sub">
    A zero-jargon guide to understanding, explaining, and presenting our cloud-native e-commerce platform on AWS EKS — even if you have never touched Kubernetes, Terraform, or AWS before.
  </p>
  <div class="stats-row">
    <div class="stat-pill"><span class="stat-val">12 Containers</span><span class="stat-lbl">8 microservices + 4 stateful stores</span></div>
    <div class="stat-pill"><span class="stat-val">3 AWS AZs</span><span class="stat-lbl">Private nodes + 1 public ALB</span></div>
    <div class="stat-pill"><span class="stat-val">100% IaC + GitOps</span><span class="stat-lbl">Terraform + Helm + Argo CD</span></div>
    <div class="stat-pill"><span class="stat-val">~$0.30–$0.35/hr</span><span class="stat-lbl">Dev session cost (~$1 for 3 hrs)</span></div>
  </div>
</div>

<h2>1. The 60-Second Elevator Pitch (What We Actually Built)</h2>
<p>
  Imagine an online robotics store called <strong>Robot Shop</strong> where customers browse products, add items to a cart, calculate shipping, and pay. Instead of writing one giant program where everything crashes together, the store is split into <strong>12 small, specialized programs</strong> (<em>containers</em>) written in 6 different languages (Node.js, Java, Python, PHP, Go, Nginx) backed by 4 data stores (MongoDB, MySQL, Redis, RabbitMQ).
</p>
<p>
  <strong>What our project engineers is the cloud platform running that store:</strong> we automated creating the AWS network and Kubernetes cluster (<strong>Terraform</strong>), wrote our own deployment blueprint (<strong>Helm</strong> on <strong>AWS EKS</strong>) so databases keep their data when pods restart and services scale automatically under load, wired automatic image builds (<strong>GitHub Actions</strong>), enabled self-healing deployments (<strong>Argo CD</strong>), and added live dashboards and alerts (<strong>Prometheus &amp; Grafana</strong>).
</p>

<div class="callout callout-green">
  <div class="callout-title">Key Distinction for Your Presentation</div>
  We did <strong>not</strong> invent the Robot Shop website (it is an archived open-source sample app by Instana, Apache-2.0). Our original engineering work is <strong>modernizing all 10 app/DB images</strong> so they build without proprietary license keys and <strong>building the entire AWS + Kubernetes + CI/CD + GitOps + Monitoring platform</strong>.
</div>

<h2>2. Why Not Just Run Everything on One Server?</h2>
<div class="grid-2">
  <div class="col card">
    <div class="card-title"><span class="badge badge-amber">Old Way</span> One Big Server (EC2 + Docker Compose)</div>
    <ul>
      <li>If traffic spikes on the cart, you must resize the entire server.</li>
      <li>If that machine crashes or reboots, the whole store goes offline.</li>
      <li>Updating one service risks breaking the live checkout flow.</li>
      <li>All apps and databases share one perimeter.</li>
    </ul>
  </div>
  <div class="col card">
    <div class="card-title"><span class="badge badge-green">Our Way</span> Kubernetes on AWS EKS</div>
    <ul>
      <li><strong>Targeted scaling:</strong> Only busy services (<code>web</code>, <code>cart</code>, <code>catalogue</code>) scale 2&rarr;5 pods automatically.</li>
      <li><strong>Zero-downtime updates:</strong> New pods pass health checks before old ones drain cleanly.</li>
      <li><strong>Self-healing:</strong> Crashed containers restart; deleted objects are restored by Argo CD in 60s.</li>
      <li><strong>Cloud isolation:</strong> Only the Load Balancer touches the internet; databases live in private subnets.</li>
    </ul>
  </div>
</div>

<h2>3. Roadmap of This Guide</h2>
<div class="toc-grid">
  <div class="toc-box">
    <strong>Part A — Concepts &amp; Architecture (Pages 2–6)</strong>
    <ul>
      <li><strong>Page 2 (Sec. 4):</strong> Plain-English Glossary (12 key terms)</li>
      <li><strong>Page 3 (Sec. 5):</strong> Level 4 — Inside the Online Store (12 containers)</li>
      <li><strong>Page 4 (Sec. 6):</strong> Level 1 — AWS Cloud Network &amp; Compute</li>
      <li><strong>Page 5 (Sec. 7):</strong> Level 2 — Kubernetes Reliability &amp; Storage</li>
      <li><strong>Page 6 (Sec. 8):</strong> Level 3 — CI/CD &amp; GitOps Automation</li>
    </ul>
  </div>
  <div class="toc-box">
    <strong>Part B — Presenting Together (Pages 7–9)</strong>
    <ul>
      <li><strong>Page 7 (Sec. 9):</strong> 8–10 Minute Group Presentation Speaker Split</li>
      <li><strong>Page 8 (Sec. 10):</strong> Audience &amp; Judge Q&amp;A Cheat Sheet (Q1–Q8)</li>
      <li><strong>Page 9 (Sec. 11–12):</strong> Live Demo Checklist, Repo Map &amp; Honest Status</li>
    </ul>
  </div>
</div>

<!-- ==================== PAGE 2: PLAIN-ENGLISH GLOSSARY ==================== -->
<div class="page-break"></div>
<h2>4. Plain-English Glossary (Zero Prior Knowledge Needed)</h2>
<p>Use this cheat sheet to translate every tool and acronym you will see in the diagrams or hear during Q&amp;A:</p>

<table>
  <thead>
    <tr>
      <th style="width: 19%;">Term / Tool</th>
      <th style="width: 39%;">Plain-English Analogy</th>
      <th style="width: 42%;">Exact Role in Our Project</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Container (Docker)</strong></td>
      <td>A sealed shipping box holding an app and its exact dependencies so it runs identically everywhere.</td>
      <td>Packages each of our 12 services/databases. We modernized all 10 app/DB Dockerfiles and push them to private AWS ECR.</td>
    </tr>
    <tr>
      <td><strong>Kubernetes &amp; AWS EKS</strong></td>
      <td>An automated factory manager running across multiple AWS servers that places boxes, checks pulses, and restarts failures.</td>
      <td>AWS EKS (v1.36) runs our Kubernetes control plane across 3 Availability Zones and manages 3–4 worker servers (<code>t3.medium</code>).</td>
    </tr>
    <tr>
      <td><strong>Pod, Deployment &amp; StatefulSet</strong></td>
      <td>A <strong>Pod</strong> is a live container box. A <strong>Deployment</strong> is for cloneable workers; a <strong>StatefulSet</strong> gives databases a fixed name and personal hard drive.</td>
      <td>8 stateless microservices use <code>Deployment</code>s. 4 data stores use <code>StatefulSet</code>s so data stays attached to pod <code>-0</code> across restarts.</td>
    </tr>
    <tr>
      <td><strong>EBS PVC &amp; <code>gp3</code></strong></td>
      <td>A persistent cloud SSD hard drive plugged into a database pod so customer/product data survives container crashes.</td>
      <td><code>aws-ebs-csi-driver</code> provisions 13 GiB total of encrypted AWS <code>gp3</code> SSD volumes bound to the exact AZ of each database pod.</td>
    </tr>
    <tr>
      <td><strong>VPC, Subnets, ALB &amp; NAT</strong></td>
      <td>A gated building: <strong>ALB</strong> is the front reception desk; <strong>Private Subnets</strong> are locked back rooms; <strong>NAT</strong> is a one-way outgoing mail slot.</td>
      <td>Public subnets hold only the internet-facing ALB &amp; 1 NAT Gateway. Private subnets hold all EKS nodes and pods, unreachable directly from outside.</td>
    </tr>
    <tr>
      <td><strong>Terraform (IaC)</strong></td>
      <td>Writing cloud infrastructure (networks, servers, permissions) as versioned code instead of clicking buttons in the AWS console.</td>
      <td>Split into 2 roots: <code>cluster/</code> builds the VPC, EKS, ECR, and OIDC roles; <code>addons/</code> installs storage class, ALB controller, metrics-server, and Argo CD.</td>
    </tr>
    <tr>
      <td><strong>Helm</strong></td>
      <td>A configurable Kubernetes blueprint where swapping one settings file switches between free laptop testing and AWS cloud.</td>
      <td>Our custom chart in <code>helm/</code> uses <code>values.yaml</code> for local Kind testing and <code>values-dev.yaml</code> for AWS EKS (ECR tags, ALB, scaling, PVCs).</td>
    </tr>
    <tr>
      <td><strong>HPA &amp; PDB</strong></td>
      <td><strong>HPA</strong> is cruise control adding/removing copies on load. <strong>PDB</strong> forbids maintenance from killing the last healthy copy.</td>
      <td><code>HPA</code> scales <code>web</code>, <code>cart</code>, <code>catalogue</code> from 2 to 5 pods at 70% CPU. <code>PDB</code> enforces <code>minAvailable: 1</code> across all 8 services.</td>
    </tr>
    <tr>
      <td><strong>OIDC &amp; IRSA</strong></td>
      <td>Short-lived cryptographic visitor badges issued on demand instead of storing permanent AWS passwords in files.</td>
      <td>Pods (<code>IRSA</code>) and GitHub Actions (<code>OIDC</code>) swap signed tokens for temporary AWS permissions — zero static AWS access keys anywhere.</td>
    </tr>
    <tr>
      <td><strong>GitHub Actions (CI)</strong></td>
      <td>An automated factory triggered on <code>git push</code> that rebuilds, security-scans, and publishes updated container images.</td>
      <td><code>images.yml</code> detects only changed service folders, builds <code>linux/amd64</code> images, scans with Trivy, pushes to ECR, and updates <code>helm/values-dev.yaml</code>.</td>
    </tr>
    <tr>
      <td><strong>Argo CD (GitOps)</strong></td>
      <td>A cluster watchdog that treats Git as the single source of truth and auto-syncs changes or reverts manual edits.</td>
      <td>Polls our private GitHub repo every 60s via a read-only SSH Deploy Key, keeping Robot Shop and monitoring in sync with Git.</td>
    </tr>
    <tr>
      <td><strong>Prometheus &amp; Grafana</strong></td>
      <td>A telemetry collector (Prometheus) and wall dashboard (Grafana) tracking CPU, memory, pod health, and alert rules.</td>
      <td>Deployed via <code>kube-prometheus-stack</code> with 12h retention and 2 custom alerts: <code>RobotshopHPAMaxedOut</code> and <code>RobotshopPodNotReady</code>.</td>
    </tr>
  </tbody>
</table>

<div class="callout callout-blue">
  <div class="callout-title">How All Pieces Connect in One Sentence</div>
  <strong>Terraform</strong> builds the AWS cloud house &rarr; <strong>GitHub Actions</strong> builds and pushes app images to <strong>ECR</strong> &rarr; <strong>Helm</strong> packages the Kubernetes rules &rarr; <strong>Argo CD</strong> continuously syncs them onto <strong>EKS</strong> &rarr; <strong>Prometheus &amp; Grafana</strong> watch health and fire alerts.
</div>

<!-- ==================== PAGE 3: LEVEL 4 APPLICATION ==================== -->
<div class="page-break"></div>
<h2>5. Inside the Online Store (Level 4: Microservices &amp; Data Tier)</h2>
<p>
  Explain the <strong>application</strong> first when presenting — audiences understand an e-commerce checkout immediately. Traffic enters at the Load Balancer (<code>ALB</code>), hits the storefront gateway (<code>web</code>), and fans out to specialized backend services.
</p>

<div class="diagram-box">
  <img src="{img_uri('level4-microservices-data.png')}" alt="Level 4 Application Microservices and Stateful Data Tier" />
  <div class="diagram-caption"><strong>Figure 1 (Level 4):</strong> End-to-end storefront architecture showing the Nginx/AngularJS entrypoint, 2-tier stateless APIs, 4 persistent StatefulSets, and asynchronous RabbitMQ order processing.</div>
</div>

<div class="grid-2">
  <div class="col card">
    <div class="card-title">Step-by-Step Shopper Journey</div>
    <ol>
      <li><strong>Browse catalog:</strong> Browser loads HTML/JS from <code>web</code> (Nginx). Angular calls <code>/api/catalogue</code> &rarr; <code>catalogue</code> reads products from <strong>MongoDB</strong>.</li>
      <li><strong>Add to cart:</strong> <code>cart</code> verifies valid SKU &amp; price against <code>catalogue</code>, then saves the shopping cart in <strong>Redis</strong>.</li>
      <li><strong>Shipping quote:</strong> <code>shipping</code> (Java) searches destination coordinates in a 16 MB city dump inside <strong>MySQL</strong> and posts the shipping fee to <code>cart</code>.</li>
      <li><strong>Pay &amp; dispatch:</strong> <code>payment</code> (Python) verifies the user via <code>user</code>, clears the cart, and drops an order message into <strong>RabbitMQ</strong>. The <code>dispatch</code> (Go) worker consumes it asynchronously so checkout returns immediately.</li>
    </ol>
  </div>
  <div class="col card">
    <div class="card-title">Why 4 Data Stores Exist &amp; What We Fixed</div>
    <ul>
      <li><strong>MongoDB (<code>5Gi</code>):</strong> Product catalog &amp; registered user profiles (flexible JSON documents).</li>
      <li><strong>MySQL (<code>5Gi</code>):</strong> Relational world cities table &amp; product star ratings.</li>
      <li><strong>Redis (<code>1Gi</code>):</strong> In-memory store for active carts + AOF disk persistence.</li>
      <li><strong>RabbitMQ (<code>2Gi</code>):</strong> Message queue decoupling payment from order fulfillment.</li>
      <li><strong>Fixes we shipped:</strong> Stripped Instana license blocker in <code>web</code>, added SPA refresh fallback, fixed Express <code>res.send(500)</code> crash in <code>user</code>, mounted MySQL PVC on custom <code>/data</code>, and fixed a 2s MySQL 5.7 startup OOMKill using <code>ulimit -n 1024</code>.</li>
    </ul>
  </div>
</div>

<!-- ==================== PAGE 4: LEVEL 1 AWS NETWORK ==================== -->
<div class="page-break"></div>
<h2>6. The Cloud Foundation (Level 1: AWS VPC &amp; EKS Compute)</h2>
<p>
  Zoom out to AWS: everything runs inside an isolated virtual network (<strong>VPC</strong> <code>10.0.0.0/16</code>) across <strong>3 Availability Zones</strong> (separate physical data centers in <code>us-east-1</code>) for fault isolation.
</p>

<div class="diagram-box">
  <img src="{img_uri('level1-aws-eks-network.png')}" alt="Level 1 AWS Network and EKS Compute Boundary" />
  <div class="diagram-caption"><strong>Figure 2 (Level 1):</strong> AWS network perimeter showing public subnets (ALB + Single NAT Gateway), private subnets (EKS v1.36 AL2023 worker nodes + EBS volumes), and managed AWS services (ECR, IAM OIDC, CloudWatch).</div>
</div>

<div class="grid-2">
  <div class="col card">
    <div class="card-title">Public vs. Private Subnets (Security Boundary)</div>
    <ul>
      <li><strong>Public Subnets:</strong> Hold only the internet-facing <strong>Application Load Balancer (ALB)</strong> and a <strong>Single NAT Gateway</strong>.</li>
      <li><strong>Private Subnets:</strong> Hold all Kubernetes worker nodes (<code>t3.medium</code>), application pods, and databases — zero public IPs on worker servers.</li>
      <li><strong>Direct Pod Routing (<code>target-type: ip</code>):</strong> ALB sends HTTP traffic straight to each <code>web</code> pod's private VPC ENI IP rather than bouncing through extra NodePort hops.</li>
      <li><strong>Why 1 NAT instead of 3?</strong> Running 1 NAT Gateway in AZ 0 cuts fixed NAT hourly cost by 67% in dev (<code>~$0.045/hr</code> vs. <code>$0.135/hr</code>) while still allowing outbound ECR pulls and Git syncs.</li>
    </ul>
  </div>
  <div class="col card">
    <div class="card-title">Node Density &amp; Keyless Permissions</div>
    <ul>
      <li><strong>Beating the 17-Pod Limit:</strong> Standard <code>t3.medium</code> instances hit an AWS IP cap of 17 pods per node. We enabled <strong>VPC CNI Prefix Delegation</strong> (<code>/28</code> IP blocks) + an AL2023 Launch Template setting <code>maxPods: 110</code>, plus enforced IMDSv2.</li>
      <li><strong>Two Terraform Roots:</strong> <code>cluster/</code> creates VPC, EKS 1.36, 12 immutable ECR repos, and GitHub OIDC; <code>addons/</code> runs second so Kubernetes/Helm providers never race cluster creation.</li>
      <li><strong>No Static AWS Passwords:</strong> IAM OIDC lets controllers (<code>ebs-csi-driver</code>, <code>alb-controller</code>) and GitHub Actions assume scoped temporary roles.</li>
    </ul>
  </div>
</div>

<!-- ==================== PAGE 5: LEVEL 2 KUBERNETES PLATFORM ==================== -->
<div class="page-break"></div>
<h2>7. Inside Kubernetes (Level 2: Ownership, Scaling &amp; Storage)</h2>
<p>
  Inside EKS, workloads are isolated into <strong>4 namespaces</strong>, and ownership never overlaps: <strong>Terraform</strong> owns bootstrap plumbing; <strong>Argo CD</strong> owns the application and monitoring stack.
</p>

<div class="diagram-box">
  <img src="{img_uri('level2-k8s-platform.png')}" alt="Level 2 Kubernetes Namespaces Add-ons and Ownership" />
  <div class="diagram-caption"><strong>Figure 3 (Level 2):</strong> Clean separation of ownership between Terraform (<code>kube-system</code> + <code>argocd</code> install) and Argo CD (<code>robotshop</code> + <code>monitoring</code>), plus scaling, storage provisioning, and metrics loops.</div>
</div>

<div class="grid-2">
  <div class="col card">
    <div class="card-title">How Scaling &amp; Zero-Downtime Work</div>
    <ul>
      <li><strong>HPA v2 Autoscaling:</strong> <code>metrics-server</code> (2x) feeds CPU metrics to <code>HPA</code>, scaling <code>web</code>, <code>cart</code>, and <code>catalogue</code> from <strong>2 to 5 pods</strong> above 70% CPU (120s scale-down window).</li>
      <li><strong>Stopping Argo vs. HPA Fights:</strong> Our Helm template omits <code>replicas:</code> when HPA is active — otherwise Argo CD <code>selfHeal</code> would keep resetting scaled-out pods back to 2.</li>
      <li><strong>Zero-Downtime Draining:</strong> Pods wait via <code>preStop</code> hooks (15s on <code>web</code>, 5s on APIs) while the ALB finishes its 30s deregistration delay.</li>
      <li><strong>Zone Spread &amp; PDBs:</strong> <code>topologySpreadConstraints</code> spread pods across 3 AZs; <code>PodDisruptionBudget</code> (<code>minAvailable: 1</code>) blocks drains from taking any service offline.</li>
    </ul>
  </div>
  <div class="col card">
    <div class="card-title">Stateful Storage &amp; Light Monitoring</div>
    <ul>
      <li><strong>EBS Persistence (<code>WaitForFirstConsumer</code>):</strong> Our <code>gp3</code> StorageClass waits until Kubernetes schedules a database pod into an AZ before creating its EBS disk in that <em>exact AZ</em>. If the pod dies, it restarts there and reattaches the same disk with data intact.</li>
      <li><strong>Honest Dev Trade-off:</strong> Persistence protects against <em>pod crashes</em>, not <em>AZ outages</em>, because single-replica EBS disks cannot cross AZs (production uses Multi-AZ RDS/DocumentDB).</li>
      <li><strong>Observability (<code>monitoring</code>):</strong> <code>kube-prometheus-stack</code> uses bounded RAM, <code>12h</code>/<code>2GB</code> retention, disabled AWS control-plane scrapers, and 2 custom alerts: <code>RobotshopHPAMaxedOut</code> &amp; <code>RobotshopPodNotReady</code>.</li>
    </ul>
  </div>
</div>

<!-- ==================== PAGE 6: LEVEL 3 CI/CD & GITOPS ==================== -->
<div class="page-break"></div>
<h2>8. Automation Pipeline (Level 3: CI/CD &amp; GitOps Delivery)</h2>
<p>
  Developers never run manual <code>kubectl apply</code> or <code>docker push</code> after modifying application code. Every push to GitHub flows automatically through build, security scan, Git tag promotion, and cluster rollout.
</p>

<div class="diagram-box diagram-wide">
  <img src="{img_uri('level3-cicd-gitops.png')}" alt="Level 3 CI/CD and GitOps Delivery Flow" />
  <div class="diagram-caption"><strong>Figure 4 (Level 3):</strong> Pull-request lint/validation gates and the 8-step main-branch delivery pipeline from developer commit to EKS zero-downtime rollout.</div>
</div>

<div class="grid-2">
  <div class="col card">
    <div class="card-title">Step-by-Step Pipeline Walkthrough</div>
    <ol>
      <li><strong>PR Safety Gates:</strong> PRs automatically run <code>helm lint</code> + <code>helm template</code> (<code>chart-ci.yml</code>) and <code>terraform fmt</code> + <code>validate</code> (<code>terraform-ci.yml</code>).</li>
      <li><strong>Smart Path Filtering:</strong> Pushing to <code>main</code> runs <code>dorny/paths-filter</code> so changing <code>services/catalogue</code> rebuilds <em>only</em> <code>catalogue</code>, not all 10 images.</li>
      <li><strong>Passwordless OIDC Push:</strong> GitHub Actions exchanges an OIDC token (matching GitHub's immutable numeric repo ID format) for IAM role <code>robotshop-dev-gha-ecr-push</code> and pushes <code>sha-&lt;7&gt;</code>.</li>
      <li><strong>Trivy Scan + GitOps Bump:</strong> Trivy scans HIGH/CRITICAL CVEs (non-blocking in dev); <code>yq</code> updates <code>helm/values-dev.yaml</code> and pushes <code>[skip ci]</code>.</li>
      <li><strong>Pull-Based Sync:</strong> Argo CD polls every 60s via read-only SSH Deploy Key and rolls out cleanly.</li>
    </ol>
  </div>
  <div class="col card">
    <div class="card-title">Why GitOps Matters &amp; 1-Command Rollback</div>
    <ul>
      <li><strong>CI never holds cluster admin keys:</strong> GitHub Actions can <em>only</em> push images to ECR and update 1 YAML tag — it has zero direct access to the EKS API.</li>
      <li><strong>Drift auto-correction (<code>selfHeal</code>):</strong> If anyone manually scales or deletes a service on EKS, Argo CD detects the mismatch with Git and restores declared state.</li>
      <li><strong>1-Command Rollback:</strong> Every deployed version is a Git commit in <code>helm/values-dev.yaml</code>; rolling back a bad deploy is simply <code>git revert HEAD &amp;&amp; git push</code>.</li>
      <li><strong>Boundary rule:</strong> Terraform manages AWS &amp; bootstrap add-ons; Argo CD manages app/monitoring workloads.</li>
    </ul>
  </div>
</div>

<div class="callout callout-amber">
  <div class="callout-title">Real Engineering Bugs Solved During Build (Great Presentation Stories)</div>
  <ul style="margin-bottom: 0;">
    <li><strong>MySQL 2-second OOMKill:</strong> Modern container runtimes pass a 1M+ open-files limit (<code>RLIMIT_NOFILE</code>), causing MySQL 5.7 to pre-allocate gigabytes at startup and OOMKill immediately; wrapping startup with <code>ulimit -n 1024</code> resolved it.</li>
    <li><strong>GitHub OIDC Claim Mismatch:</strong> AWS STS rejected GitHub tokens until IAM trust matched GitHub's newer immutable ID format (<code>repo:owner@id/repo@id:ref:refs/heads/main</code>).</li>
    <li><strong>Grafana Argo Drift Loop:</strong> Grafana's chart regenerated secret checksums on every Helm render, causing perpetual <code>OutOfSync</code> drift until suppressed via <code>ignoreDifferences</code>.</li>
  </ul>
</div>

<!-- ==================== PAGE 7: PRESENTATION PLAYBOOK ==================== -->
<div class="page-break"></div>
<h2>9. Group Presentation Playbook (8–10 Minute Speaker Split)</h2>
<p>Divide the presentation into <strong>4 balanced segments (~2–2.5 minutes each)</strong> aligned directly with the 4 diagrams. Each teammate owns one clear part of the story:</p>

<div class="speaker-card">
  <div class="card-title"><span class="badge badge-blue">Speaker 1 (~2 min)</span> Problem Statement &amp; Application Architecture (Figure 1 / Level 4)</div>
  <ul>
    <li><strong>Opening hook:</strong> "Modern apps aren't one big monolith — we deployed a 12-container polyglot e-commerce store across 6 languages and 4 databases on AWS EKS, focusing on Kubernetes reliability rather than just 'making it boot'."</li>
    <li><strong>Walk through checkout:</strong> Explain <code>web</code> (Nginx) &rarr; <code>catalogue</code> / <code>cart</code> / <code>shipping</code> / <code>payment</code> &rarr; <strong>RabbitMQ</strong> async handoff to <code>dispatch</code>.</li>
    <li><strong>Key detail to mention:</strong> Modernized the archived upstream app (stripped Instana license lock-in, fixed SPA refresh routing, fixed MySQL <code>RLIMIT_NOFILE</code> startup crash).</li>
  </ul>
</div>

<div class="speaker-card">
  <div class="card-title"><span class="badge badge-green">Speaker 2 (~2 min)</span> AWS Cloud Network, Terraform &amp; Security Boundary (Figure 2 / Level 1)</div>
  <ul>
    <li><strong>Core point:</strong> "All AWS infrastructure is reproducible code split across two Terraform roots — <code>cluster/</code> and <code>addons/</code> — so Kubernetes/Helm providers never race cluster creation."</li>
    <li><strong>Explain the security boundary:</strong> Public subnets hold only the internet-facing ALB and 1 cost-saving NAT Gateway; all EKS nodes &amp; databases live in private subnets across 3 AZs.</li>
    <li><strong>Key detail to mention:</strong> Beat the 17-pod <code>t3.medium</code> ENI IP cap using VPC CNI Prefix Delegation (<code>maxPods: 110</code>) and zero static AWS keys (OIDC + IRSA).</li>
  </ul>
</div>

<div class="speaker-card">
  <div class="card-title"><span class="badge badge-amber">Speaker 3 (~2.5 min)</span> Kubernetes Workload Design, Storage &amp; Resilience (Figure 3 / Level 2)</div>
  <ul>
    <li><strong>Core point:</strong> "We authored our own DRY Helm chart (<code>services.yaml</code> loop for 8 stateless services + 4 <code>StatefulSet</code>s) instead of reusing an outdated upstream chart."</li>
    <li><strong>Explain availability:</strong> HPA scales <code>web</code> / <code>cart</code> / <code>catalogue</code> (2&ndash;5 pods), PDBs protect <code>minAvailable: 1</code>, zone spreading balances across 3 AZs, and <code>preStop</code> + 30s ALB drain prevent dropped requests.</li>
    <li><strong>Explain stateful data honestly:</strong> <code>WaitForFirstConsumer</code> binds EBS <code>gp3</code> volumes to the pod's AZ; data survives pod restarts, while single-replica DBs are an explicit dev trade-off vs. production RDS.</li>
  </ul>
</div>

<div class="speaker-card">
  <div class="card-title"><span class="badge badge-slate">Speaker 4 (~2.5 min)</span> CI/CD, GitOps, Monitoring &amp; Cost Discipline (Figure 4 / Level 3)</div>
  <ul>
    <li><strong>Core point:</strong> "Once code is pushed, nobody runs <code>kubectl</code> manually — GitHub Actions builds only changed services via OIDC, pushes to ECR, scans with Trivy, and commits the tag to Git."</li>
    <li><strong>Explain GitOps &amp; Monitoring:</strong> Argo CD syncs within 60s and heals manual drift; lightweight <code>kube-prometheus-stack</code> provides dashboards and 2 custom alerts without overloading <code>t3.medium</code> nodes.</li>
    <li><strong>Strong closing:</strong> Quote real dev cost (<code>~$0.30–$0.35/hr</code>, ~<code>$1</code> per 3-hr session) and clean teardown via <code>make down</code> + <code>verify-destroyed</code> so zero orphaned ALBs or EBS volumes leak money.</li>
  </ul>
</div>

<div class="callout callout-green">
  <div class="callout-title">3 Golden Presenting Tips for Teammates</div>
  <ul style="margin-bottom: 0;">
    <li><strong>Always say "why", not just tool names:</strong> Don't say "We used HPA and PDB." Say "We added HPA so busy services auto-scale 2&rarr;5 pods, and PDB so Kubernetes never takes a service offline during node maintenance."</li>
    <li><strong>Own the trade-offs openly:</strong> Judges respect hearing "We chose 1 NAT Gateway and single-replica StatefulSets to keep dev at ~$0.35/hr, and in production we'd move to 3 NATs and Multi-AZ RDS."</li>
    <li><strong>Stay accurate on scope:</strong> Present Phases 0–10 as built and running; clearly frame chaos drills &amp; Pod Security hardening (Phases 11–12) as next steps.</li>
  </ul>
</div>

<!-- ==================== PAGE 8: Q&A CHEAT SHEET ==================== -->
<div class="page-break"></div>
<h2>10. Audience &amp; Judge Q&amp;A Cheat Sheet</h2>
<p>If an audience member or evaluator asks a tough technical question, use these crisp, accurate answers:</p>

<div class="qa-item">
  <div class="qa-q">Q1: Why use AWS EKS instead of simpler AWS ECS or a single EC2 VM with Docker Compose?</div>
  <p class="qa-a"><strong>Answer:</strong> An EC2 VM is a single point of failure with no autoscaling or rolling drains. ECS works well for AWS-only stateless apps, but EKS gave us portable Kubernetes StatefulSets with AZ-bound EBS storage, Helm packaging, HPA/PDB controls, and Argo CD GitOps — with free local parity on Kind.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q2: What happens if the MySQL or MongoDB pod crashes? Does customer data disappear?</div>
  <p class="qa-a"><strong>Answer:</strong> No. Both run as StatefulSets attached to persistent AWS <code>gp3</code> EBS volumes (at <code>/data</code> for MySQL and <code>/data/db</code> for MongoDB). Kubernetes restarts the pod in the same Availability Zone and reattaches the exact same EBS volume, keeping all data intact.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q3: What happens if an entire AWS Availability Zone (data center) goes down?</div>
  <p class="qa-a"><strong>Answer:</strong> Stateless microservices (running 2+ replicas spread across 3 AZs) keep serving traffic from the remaining 2 AZs. However, our single-replica databases stay stuck until their AZ recovers because EBS volumes are AZ-locked. In production, we would replace them with Multi-AZ RDS/DocumentDB or 3-node replicated database operators.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q4: How do pods and GitHub Actions authenticate to AWS without leaking API keys?</div>
  <p class="qa-a"><strong>Answer:</strong> Both use OIDC token federation (zero static IAM access keys). Inside EKS, IRSA gives <code>ebs-csi-driver</code> and <code>aws-load-balancer-controller</code> temporary credentials tied strictly to their Kubernetes ServiceAccounts. In CI, GitHub Actions assumes <code>robotshop-dev-gha-ecr-push</code> scoped only to our 12 ECR repositories.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q5: How do you prevent Argo CD from overwriting HPA replica scaling?</div>
  <p class="qa-a"><strong>Answer:</strong> In <code>helm/templates/services.yaml</code>, whenever <code>hpa.enabled</code> is true (on <code>web</code>, <code>cart</code>, <code>catalogue</code>), the Helm chart omits the <code>replicas:</code> field from the Deployment manifest so Argo CD never treats HPA scale-outs as configuration drift.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q6: What prevents dropped HTTP requests while updating or scaling down pods?</div>
  <p class="qa-a"><strong>Answer:</strong> Three mechanisms work together: readiness probes stop new traffic from entering shutting-down pods, <code>preStop</code> sleep hooks (15s on <code>web</code>, 5s on APIs) hold the container open while ALB target deregistration (<code>30s</code>) and EndpointSlice updates propagate, and PDBs ensure at least 1 replica stays available.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q7: Why isn't Trivy blocking builds when it finds CVEs, and why are dev DB passwords in <code>values.yaml</code>?</div>
  <p class="qa-a"><strong>Answer:</strong> Upstream Robot Shop uses older runtimes (<code>mysql:5.7</code>, <code>mongo:5</code>, Java 8) that carry known OS CVEs, so Trivy runs in report-only mode (<code>exit-code: 0</code>) for dev visibility. Upstream hardcoded DB defaults remain in <code>values.yaml</code> as a known dev gap; External Secrets Operator + AWS Secrets Manager and Pod Security enforcement are planned in the Phase 12 security pass.</p>
</div>

<div class="qa-item">
  <div class="qa-q">Q8: How much does this cost to run, and how do you avoid surprise AWS bills?</div>
  <p class="qa-a"><strong>Answer:</strong> About <code>$0.30–$0.35/hr</code> while running (~$1 for a 3-hour work session), mostly from the EKS control plane (<code>$0.10/hr</code>), 3–4 <code>t3.medium</code> nodes, 1 NAT Gateway, and the ALB. We run <code>make down</code> after sessions — which deletes Argo apps, Ingresses, and PVCs before destroying Terraform — and verify zero leftovers with <code>make verify-destroyed</code>.</p>
</div>

<!-- ==================== PAGE 9: DEMO, REPO MAP & STATUS ==================== -->
<div class="page-break"></div>
<h2>11. Live Demo Checklist &amp; Repository Map</h2>
<p>Use this quick reference if you are demonstrating the live cluster or pointing to code during the presentation:</p>

<table>
  <thead>
    <tr>
      <th style="width: 22%;">Screen / Demo</th>
      <th style="width: 39%;">How to Open / Command</th>
      <th style="width: 39%;">What to Point Out</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Live Storefront (ALB)</strong></td>
      <td><code>kubectl get ingress -n robotshop</code> &rarr; open ALB URL</td>
      <td>Browse products, add to cart, compute city shipping (MySQL), complete checkout (RabbitMQ + dispatch).</td>
    </tr>
    <tr>
      <td><strong>Argo CD UI</strong></td>
      <td><code>kubectl port-forward svc/argocd-server -n argocd 8081:80</code></td>
      <td>Show <code>root</code>, <code>robotshop</code>, and <code>kube-prometheus-stack</code> Synced/Healthy; scale manually to demo self-heal.</td>
    </tr>
    <tr>
      <td><strong>Grafana Dashboards</strong></td>
      <td><code>kubectl port-forward svc/kube-prometheus-stack-grafana -n monitoring 3000:80</code></td>
      <td>Show cluster/pod CPU &amp; memory graphs plus Prometheus alert rules (<code>RobotshopHPAMaxedOut</code>).</td>
    </tr>
    <tr>
      <td><strong>GitHub Actions CI</strong></td>
      <td>Open <code>.github/workflows/images.yml</code> runs</td>
      <td>Show path-filtered single-service build, Trivy scan table, and automated <code>[skip ci]</code> commit.</td>
    </tr>
  </tbody>
</table>

<h3>Where Each Component Lives in Git</h3>
<table>
  <thead>
    <tr>
      <th style="width: 25%;">Folder / File</th>
      <th style="width: 75%;">What Lives There (Plain-English Summary)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>services/</code></td>
      <td>Modernized source code &amp; Dockerfiles for all 10 custom-built Robot Shop services + local <code>docker-compose.yaml</code>.</td>
    </tr>
    <tr>
      <td><code>infra/</code></td>
      <td>Two-root Terraform (<code>envs/dev/cluster/</code> for VPC/EKS/ECR/OIDC; <code>envs/dev/addons/</code> for ALB/Storage/Argo CD).</td>
    </tr>
    <tr>
      <td><code>helm/</code></td>
      <td>Our custom Helm chart: <code>templates/services.yaml</code>, <code>hpa.yaml</code>, <code>pdb.yaml</code>, 4 StatefulSets, <code>values.yaml</code> (Kind), <code>values-dev.yaml</code> (EKS).</td>
    </tr>
    <tr>
      <td><code>gitops/</code></td>
      <td>Argo CD App-of-Apps (<code>bootstrap/root-app.yaml</code>), <code>apps/robotshop.yaml</code>, and multi-source <code>kube-prometheus-stack.yaml</code>.</td>
    </tr>
    <tr>
      <td><code>.github/workflows/</code></td>
      <td>CI pipelines: <code>images.yml</code> (OIDC build/scan/tag bump), <code>chart-ci.yml</code> (Helm lint/render), <code>terraform-ci.yml</code> (fmt/validate).</td>
    </tr>
    <tr>
      <td><code>scripts/</code> &amp; <code>Makefile</code></td>
      <td>Automation helpers: <code>make cluster-up</code>, <code>make addons-up</code>, <code>make gitops-up</code>, <code>make down</code> (cleanup + destroy), <code>make verify-destroyed</code>.</td>
    </tr>
    <tr>
      <td><code>docs/</code></td>
      <td>Architecture Decision Records (<code>decisions/0001–0004</code>), <code>troubleshooting-log.md</code>, diagrams, and this study guide.</td>
    </tr>
  </tbody>
</table>

<h2>12. Honest Project Status (What Is Done vs. Upcoming Phases)</h2>
<table>
  <thead>
    <tr>
      <th style="width: 23%;">Phase Range</th>
      <th style="width: 18%;">Status</th>
      <th style="width: 59%;">What You Can Claim Confidently Today</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Phases 0–10</strong><br/>(Core Build)</td>
      <td><span class="badge badge-green">Implemented</span></td>
      <td>10 modernized app/DB images + 2 mirrored images, local Kind &amp; AWS EKS Helm chart, two-root Terraform (VPC/EKS/ECR/OIDC + add-ons), ALB IP Ingress, Argo CD App-of-Apps, GitHub Actions OIDC CI, HPA/PDB/zone spread/<code>preStop</code>, StatefulSet EBS PVCs, and <code>kube-prometheus-stack</code> + 2 alerts.</td>
    </tr>
    <tr>
      <td><strong>Phase 11</strong><br/>(Failure Drills)</td>
      <td><span class="badge badge-amber">Next / Pending</span></td>
      <td>Formal documented failure drills with screenshots/evidence (pod kill, node drain, AZ drain simulation, Locust HPA load test) are planned next in <code>docs/drills/</code> — do not claim drill evidence is recorded yet.</td>
    </tr>
    <tr>
      <td><strong>Phases 12–13</strong><br/>(Hardening &amp; Polish)</td>
      <td><span class="badge badge-slate">Pending</span></td>
      <td>Pod Security Standards enforcement, External Secrets / secret rotation, remaining ADRs (<code>0005+</code>), operational runbooks, cost log, and demo video recording.</td>
    </tr>
  </tbody>
</table>

</body>
</html>
"""


if __name__ == "__main__":
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=HTML_DOC, base_url=str(ROOT)).write_pdf(str(OUT_PDF))
    print(f"Generated {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KiB)")
