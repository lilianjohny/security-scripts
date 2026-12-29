output "vm_public_ip" {
  value = azurerm_public_ip.vm.ip_address
}

output "ssh_command" {
  value = "ssh -i ~/.ssh/azure_training ${var.admin_username}@${azurerm_public_ip.vm.ip_address}"
}