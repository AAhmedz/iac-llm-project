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

resource "azurerm_storage_account" "media" {
  name                            = "acmemediastore"
  resource_group_name             = "rg-media"
  location                        = "westeurope"
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_container" "media" {
  name                  = "media"
  storage_account_name  = azurerm_storage_account.media.name
  container_access_type = "blob"
}
