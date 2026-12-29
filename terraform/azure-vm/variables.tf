variable "location" {
  description = "Azure region for all resources"
  type        = string
  default     = "eastus"
}

variable "my_ip" {
  description = "Your public IPv4 address. The only address allowed to SSH in."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{1,3}(\\.[0-9]{1,3}){3}$", var.my_ip))
    error_message = "my_ip must be an IPv4 address such as 198.51.100.7."
  }
}

variable "tags" {
  description = "Tags applied to every resource"
  type        = map(string)
  default = {
    owner   = "lilian"
    purpose = "training"
  }
}


variable "admin_username" {
  description = "Admin user on the VM"
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key_path" {
  description = "Path to the SSH public key allowed to log in"
  type        = string
  default     = "~/.ssh/azure_training.pub"
}

variable "vm_size" {
  description = "VM size (Standard_B1s is included in the Azure free account)"
  type        = string
  default     = "Standard_B1s"
}