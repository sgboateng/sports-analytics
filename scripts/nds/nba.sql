--create nba table:
use SportsAnalytics
go

--drop and create table if exists:
if exists 
  (select * from sys.tables
   where name = 'NBA')
drop table NBA
go

create table NBA
(
    [Date]			date not null,
    Home			varchar(255) not null,
    HomeScoreQ1		int not null,
    HomeScoreQ2		int not null,
    HomeScoreQ3		int not null,
    HomeScoreQ4		int not null,
    HomeTotalScore	int not null,
    HomeOT1			int not null,
    HomeOT2			int not null,
    HomeOT3			int not null,
    Away			varchar(255) not null,
    AwayScoreQ1		int not null,
    AwayScoreQ2		int not null,
    AwayScoreQ3		int not null,
    AwayScoreQ4		int not null,
    AwayTotalScore	int not null,
    AwayOT1			int not null,
    AwayOT2			int not null,
    AwayOT3			int not null,
    Winner			varchar(255) not null,
    Loser			varchar(255) not null,
    SeasonYear		int not null,
    SeasonID		int not null,
    LeagueID		int not null,

constraint UCNBAArchives unique([Date], Home, HomeScoreQ1, HomeScoreQ2, HomeScoreQ3, HomeScoreQ4, HomeTotalScore, HomeOT1, HomeOT2, HomeOT3, Away, AwayScoreQ1, AwayScoreQ2, AwayScoreQ3, AwayScoreQ4, AwayTotalScore, AwayOT1, AwayOT2, AwayOT3, Winner, Loser, SeasonYear, SeasonID, LeagueID)
)
go

--drop and re-create index if exists else create:
if exists
  (select * from sys.indexes 
   where name = 'NBADate' 
   and object_id = object_id('NBA'))
drop index NBA.NBADate
go

create index NBADate
  on Soccer([Date])
go

if exists
  (select * from sys.indexes 
   where name = 'NBASeasonYear' 
   and object_id = object_id('NBA'))
drop index NBA.NBASeasonYear
go

create index NBASeasonYear
  on NBA(SeasonYear)
go