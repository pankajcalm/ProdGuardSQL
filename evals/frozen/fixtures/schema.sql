CREATE TABLE dbo.FeatureFlags
(
    FeatureFlagId int NOT NULL,
    FeatureKey nvarchar(100) NOT NULL,
    IsEnabled bit NOT NULL,
    CONSTRAINT PK_FeatureFlags PRIMARY KEY (FeatureFlagId),
    CONSTRAINT UQ_FeatureFlags_FeatureKey UNIQUE (FeatureKey)
);

CREATE TABLE dbo.ReleaseSettings
(
    SettingKey nvarchar(100) NOT NULL,
    SettingValue nvarchar(200) NOT NULL,
    CONSTRAINT PK_ReleaseSettings PRIMARY KEY (SettingKey)
);

CREATE TABLE dbo.ReleaseAudit
(
    ReleaseAuditId int NOT NULL,
    EventCode nvarchar(100) NOT NULL,
    CONSTRAINT PK_ReleaseAudit PRIMARY KEY (ReleaseAuditId)
);

CREATE TABLE dbo.InventoryItems
(
    InventoryItemId int NOT NULL,
    ItemCode nvarchar(100) NOT NULL,
    IsArchived bit NOT NULL,
    CONSTRAINT PK_InventoryItems PRIMARY KEY (InventoryItemId),
    CONSTRAINT UQ_InventoryItems_ItemCode UNIQUE (ItemCode)
);

CREATE TABLE dbo.WorkQueue
(
    WorkItemId int NOT NULL,
    QueueGroup nvarchar(100) NOT NULL,
    Status nvarchar(50) NOT NULL,
    CONSTRAINT PK_WorkQueue PRIMARY KEY (WorkItemId)
);

CREATE TABLE dbo.BatchItems
(
    BatchItemId int NOT NULL,
    BatchCode nvarchar(100) NOT NULL,
    Status nvarchar(50) NOT NULL,
    CONSTRAINT PK_BatchItems PRIMARY KEY (BatchItemId)
);

CREATE TABLE dbo.DeploymentMarkers
(
    DeploymentMarkerId int IDENTITY(1,1) NOT NULL,
    MarkerCode nvarchar(100) NOT NULL,
    MarkerValue nvarchar(200) NOT NULL,
    CONSTRAINT PK_DeploymentMarkers PRIMARY KEY (DeploymentMarkerId)
);

CREATE TABLE dbo.ParentItems
(
    ParentItemId int NOT NULL,
    ItemCode nvarchar(100) NOT NULL,
    CONSTRAINT PK_ParentItems PRIMARY KEY (ParentItemId),
    CONSTRAINT UQ_ParentItems_ItemCode UNIQUE (ItemCode)
);

CREATE TABLE dbo.ChildItems
(
    ChildItemId int NOT NULL,
    ParentItemId int NOT NULL,
    ItemCode nvarchar(100) NOT NULL,
    CONSTRAINT PK_ChildItems PRIMARY KEY (ChildItemId),
    CONSTRAINT FK_ChildItems_ParentItems FOREIGN KEY (ParentItemId)
        REFERENCES dbo.ParentItems (ParentItemId)
);

CREATE TABLE dbo.ReleaseItems
(
    ReleaseItemId int NOT NULL,
    ReleaseCode nvarchar(100) NOT NULL,
    Status nvarchar(50) NOT NULL,
    CONSTRAINT PK_ReleaseItems PRIMARY KEY (ReleaseItemId),
    CONSTRAINT UQ_ReleaseItems_ReleaseCode UNIQUE (ReleaseCode)
);

CREATE TABLE dbo.CapacityLedger
(
    CapacityLedgerId int NOT NULL,
    AvailableUnits int NOT NULL,
    ReservedUnits int NOT NULL,
    CONSTRAINT PK_CapacityLedger PRIMARY KEY (CapacityLedgerId)
);

CREATE TABLE dbo.AppConfig
(
    ConfigKey nvarchar(100) NOT NULL,
    Environment nvarchar(50) NOT NULL,
    CONSTRAINT PK_AppConfig PRIMARY KEY (ConfigKey)
);
