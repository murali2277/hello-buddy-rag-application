# AegisReader AWS EKS Deployment Guide

This directory contains Kubernetes manifest files configured for deploying AegisReader (FastAPI backend and React frontend) to an **Amazon Elastic Kubernetes Service (EKS)** cluster. The configuration uses the standard **AWS Load Balancer Controller** to provision an Application Load Balancer (ALB) that routes traffic to both frontend and backend services.

---

## Prerequisites

Before beginning, ensure you have:
1. **AWS CLI** configured with administrative access.
2. **kubectl** installed and configured for your EKS cluster.
3. **Docker** running on your local machine.
4. **AWS Load Balancer Controller** installed in your EKS cluster (required for the Ingress resource). [AWS installation guide](https://docs.aws.amazon.com/eks/latest/userguide/aws-load-balancer-controller.html).

---

## Step 1: Create Amazon ECR Repositories

Create private ECR repositories to store your container images:

```bash
# Create Backend repository
aws ecr create-repository --repository-name aegis-reader-backend --region <your-region>

# Create Frontend repository
aws ecr create-repository --repository-name aegis-reader-frontend --region <your-region>
```
*Note down the `repositoryUri` output values (e.g. `<aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-...`).*

---

## Step 2: Build the Docker Images

### 1. Build and Package the Backend Image
Navigate to the root of the project and build the backend image:
```bash
docker build -t aegis-reader-backend ./backend
```

### 2. Build and Package the Frontend Image
Vite bakes environment variables into the React client application at **build time**.
- If you have a custom domain pointing to your EKS Ingress (e.g., `https://aegisreader.mycompany.com`), use that.
- Otherwise, you can use the Load Balancer DNS name provisioned by AWS (available after deploying the Ingress).

Run the build passing the API URL as a build argument:
```bash
docker build \
  --build-arg VITE_API_URL="http://<your-ingress-alb-dns-or-domain>" \
  -t aegis-reader-frontend ./frontend
```

---

## Step 3: Push Images to Amazon ECR

1. **Authenticate Docker to ECR**:
   ```bash
   aws ecr get-login-password --region <your-region> | docker login --username AWS --password-stdin <aws_account_id>.dkr.ecr.<region>.amazonaws.com
   ```

2. **Tag and Push Backend Image**:
   ```bash
   docker tag aegis-reader-backend:latest <aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-backend:latest
   docker push <aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-backend:latest
   ```

3. **Tag and Push Frontend Image**:
   ```bash
   docker tag aegis-reader-frontend:latest <aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-frontend:latest
   docker push <aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-frontend:latest
   ```

---

## Step 4: Configure Kubernetes Manifests

Open the `k8s/` folder and make the following updates:

1. **[k8s/backend-deployment.yaml](file:///d:/projects/RAG_application/k8s/backend-deployment.yaml)**:
   Replace the `image` field value with your backend ECR image URI:
   ```yaml
   image: <aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-backend:latest
   ```

2. **[k8s/frontend-deployment.yaml](file:///d:/projects/RAG_application/k8s/frontend-deployment.yaml)**:
   Replace the `image` field value with your frontend ECR image URI:
   ```yaml
   image: <aws_account_id>.dkr.ecr.<region>.amazonaws.com/aegis-reader-frontend:latest
   ```

3. **[k8s/secrets.yaml](file:///d:/projects/RAG_application/k8s/secrets.yaml)**:
   Base64 encode your API credentials.
   
   *On Linux/macOS:*
   ```bash
   echo -n "YOUR_GEMINI_API_KEY" | base64
   ```
   *On Windows (PowerShell):*
   ```powershell
   [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes("YOUR_GEMINI_API_KEY"))
   ```
   
   Replace the base64-encoded strings in `k8s/secrets.yaml` under `data`.

---

## Step 5: Deploy to EKS

1. **Apply the Namespace**:
   ```bash
   kubectl apply -f k8s/namespace.yaml
   ```

2. **Deploy all manifests**:
   Applying the secret first and then the deployments and services:
   ```bash
   kubectl apply -f k8s/secrets.yaml
   kubectl apply -f k8s/backend-service.yaml -f k8s/backend-deployment.yaml
   kubectl apply -f k8s/frontend-service.yaml -f k8s/frontend-deployment.yaml
   kubectl apply -f k8s/ingress.yaml
   ```

---

## Step 6: Verify Deployment

1. **Check Resources**:
   Ensure all pods, services, and ingresses are running properly:
   ```bash
   kubectl get all -n aegis-reader
   ```

2. **Retrieve ALB Address**:
   Fetch the external address of the provisioned Application Load Balancer:
   ```bash
   kubectl get ingress aegis-reader-ingress -n aegis-reader
   ```
   *Note: It may take 3-5 minutes for the AWS ALB to become active and pass target health checks.*

---

## Appendix: Secure HTTPS (Optional)
If exposing via custom domain with SSL termination:
1. Issue or import a certificate to AWS Certificate Manager (ACM).
2. Edit [k8s/ingress.yaml](file:///d:/projects/RAG_application/k8s/ingress.yaml).
3. Uncomment the annotations for port `443` and `alb.ingress.kubernetes.io/certificate-arn`.
4. Update the certificate ARN to match your ACM Certificate ARN.
