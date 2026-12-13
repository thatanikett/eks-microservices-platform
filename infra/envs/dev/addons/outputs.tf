output "storage_class" {
  description = "Default EBS gp3 StorageClass name"
  value       = kubernetes_storage_class_v1.gp3.metadata[0].name
}

output "alb_controller_role_arn" {
  description = "IAM role ARN used by aws-load-balancer-controller"
  value       = aws_iam_role.alb_controller.arn
}

output "argocd_port_forward_command" {
  description = "Port-forward command to access the Argo CD UI locally"
  value       = "kubectl port-forward svc/argocd-server -n argocd 8081:80"
}

