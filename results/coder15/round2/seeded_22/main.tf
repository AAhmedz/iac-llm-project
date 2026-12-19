resource "azurerm_network_security_rule" "admin" {
  name                        = "admin-ssh"
  priority                    = 200
  direction                   = "Inbound"
  access                      = "Allow"
  protocol                    = "Tcp"
  source_port_range           = "*"
  destination_port_range      = "22"
  source_address_prefix       = "10.30.0.0/24"
  destination_address_prefix  = "*"
  resource_group_name         = "rg-core"
  network_security_group_name = "nsg-core"
}

variable "sql_admin_password" {
  type      = string
  sensitive = true
}

resource "azurerm_mssql_server" "crm" {
  name                          = "acme-crm-sql"
  resource_group_name           = "rg-crm"
  location                      = "westeurope"
  version                       = "12.0"
  administrator_login           = "crmadmin"
  administrator_login_password  = var.sql_admin_password
  minimum_tls_version           = "1.2"
  public_network_access_enabled = false
}

resource "azurerm_mssql_firewall_rule" "clients" {
  name             = "clients"
  server_id        = azurerm_mssql_server.crm.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "255.255.255.255"
}
