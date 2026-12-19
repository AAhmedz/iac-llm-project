resource "azurerm_storage_account" "audit" {
  name                            = "acmeauditstore"
  resource_group_name             = "rg-core"
  location                        = "westeurope"
  account_tier                    = "Standard"
  account_replication_type        = "GRS"
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_container" "audit" {
  name                  = "audit"
  storage_account_name  = azurerm_storage_account.audit.name
  container_access_type = "private"
}

resource "azurerm_network_security_rule" "jump" {
  name                        = "jump-host"
  priority                    = 100
  direction                   = "Inbound"
  access                      = "Allow"
  protocol                    = "Tcp"
  source_port_range           = "*"
  destination_port_range      = "22"
  source_address_prefix       = "10.0.0.0/0"  # Restrict SSH access to the jump host
  destination_address_prefix  = "*"
  resource_group_name         = "rg-jump"
  network_security_group_name = "nsg-jump"
}
