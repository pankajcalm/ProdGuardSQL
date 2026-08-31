SET NOCOUNT ON;
SELECT COUNT(*) FROM dbo.CapacityLedger WHERE CapacityLedgerId IN (1101, 1102) AND ReservedUnits = 40;
