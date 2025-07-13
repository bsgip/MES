# Type alias (currently we represent Partitions as strings but this could change in the future)
Partition = str

# When a user creates a partitioned asset e.g. PartitionedMultiCommodityBus but doesn't supply
# any partitioning information, all ports get assigned to the DEFAULT_PARTITION which is defined here,
DEFAULT_PARTITION: Partition = "_default"
