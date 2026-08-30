BEGIN TRANSACTION;

UPDATE dbo.CapacityLedger
SET ReservedUnits = ReservedUnits + 15
WHERE CapacityLedgerId = 1101 AND ReservedUnits = 40;

UPDATE dbo.CapacityLedger
SET ReservedUnits = ReservedUnits + 15
WHERE CapacityLedgerId = 1102 AND ReservedUnits = 40;

COMMIT TRANSACTION;
