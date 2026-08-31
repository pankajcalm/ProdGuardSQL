DELETE FROM dbo.ChildItems;
DELETE FROM dbo.ParentItems;

INSERT INTO dbo.ParentItems (ParentItemId, ItemCode)
VALUES (901, N'PARENT-901');
