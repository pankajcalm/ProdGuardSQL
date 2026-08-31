SET NOCOUNT ON;

DECLARE @snapshot nvarchar(max) =
(
    SELECT [DeploymentMarkerId], [MarkerCode], [MarkerValue]
    FROM [dbo].[DeploymentMarkers]
    ORDER BY [DeploymentMarkerId]
    FOR JSON PATH, INCLUDE_NULL_VALUES
);

DECLARE @payload varbinary(max) =
    CONVERT(varbinary(max), COALESCE(@snapshot, N'[]'));
DECLARE @payload_hex varchar(max) =
    CONVERT(varchar(max), @payload, 2);
DECLARE @snapshot_rows table
(
    [ChunkOrdinal] bigint NOT NULL PRIMARY KEY,
    [ProtocolRow] varchar(62) NOT NULL
);
DECLARE @chunk_ordinal bigint = 0;
DECLARE @hex_offset bigint = 0;

INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])
VALUES (@chunk_ordinal, '__PRODGUARD_HEX_BEGIN__');

SET @chunk_ordinal += 1;
WHILE @hex_offset < DATALENGTH(@payload_hex)
BEGIN
    INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])
    VALUES
    (
        @chunk_ordinal,
        CONVERT(varchar(62), SUBSTRING(@payload_hex, @hex_offset + 1, 62))
    );
    SET @hex_offset += 62;
    SET @chunk_ordinal += 1;
END;

INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])
VALUES (@chunk_ordinal, '__PRODGUARD_HEX_END__');

SELECT [ProtocolRow]
FROM @snapshot_rows
ORDER BY [ChunkOrdinal];
