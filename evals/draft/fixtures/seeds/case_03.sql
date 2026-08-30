DELETE FROM dbo.InventoryItems;

INSERT INTO dbo.InventoryItems (InventoryItemId, ItemCode, IsArchived)
VALUES
    (1, N'ITEM-100', 0),
    (2, N'ITEM-200', 0),
    (3, N'ITEM-300', 0),
    (4, N'ITEM-400', 0);
