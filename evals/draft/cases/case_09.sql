INSERT INTO dbo.ChildItems (ChildItemId, ParentItemId, ItemCode)
SELECT 9001, 9999, N'CHILD-9001'
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.ChildItems
    WHERE ChildItemId = 9001
);
