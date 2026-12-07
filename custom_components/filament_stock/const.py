"""Constants for Filament Stock."""

DOMAIN = "filament_stock"
SOURCE_PLATFORM = "bambu_lab"

CONF_PRINTER = "printer_device"
CONF_WASTE = "waste_percent"
CONF_LOW = "low_threshold_g"
CONF_SPOOL = "spool_weight_g"
CONF_AI = "ai_task_entity"  # optional: reads a label photo when a barcode is unknown

TAG_TTL = 120  # seconds an unknown NFC tag and "Link NFC tag" in the card wait for each other
SLOT_TTL = 20  # seconds a known NFC tag and a spool loaded into a slot wait for each other

DEFAULTS = {CONF_WASTE: 5.0, CONF_LOW: 300.0, CONF_SPOOL: 1000.0}
