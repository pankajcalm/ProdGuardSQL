DELETE FROM dbo.CapacityLedger;

INSERT INTO dbo.CapacityLedger
    (CapacityLedgerId, AvailableUnits, ReservedUnits)
VALUES
    (1101, 60, 40),
    (1102, 60, 40);
