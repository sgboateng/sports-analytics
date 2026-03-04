--create soccer table:
use SportsAnalytics
go

--drop and create table if exists:
if exists 
  (select * from sys.tables
   where name = 'Soccer')
drop table Soccer
go

create table Soccer
(
	[Date]      date not null,
	Home        varchar(255) not null,
	HomeScore   int not null,
	Away        varchar(255) not null,
	AwayScore	  int not null,
  Winner      varchar(255) null,
  Loser       varchar(255) null,
  SeasonYear	int not null,
	LeagueID		int not null,

constraint FKSoccerLeague foreign key(LeagueID) references Leagues(Id),
constraint UCSoccerArchives unique([Date], Home, HomeScore, Away, AwayScore, Winner, Loser, SeasonYear, LeagueID)
)
go

--drop and re-create index if exists else create:
if exists
  (select * from sys.indexes 
   where name = 'SoccerDate' 
   and object_id = object_id('Soccer'))
drop index Soccer.SoccerDate
go

create index SoccerDate
  on Soccer([Date])
go

if exists
  (select * from sys.indexes 
   where name = 'SoccerSeasonYear' 
   and object_id = object_id('Soccer'))
drop index Soccer.SoccerSeasonYear
go

create index SoccerSeasonYear
  on Soccer(SeasonYear)
go

if exists
  (select * from sys.indexes 
   where name = 'SoccerLeague' 
   and object_id = object_id('Soccer'))
drop index Soccer.SoccerLeagueID
go

create index SoccerLeagueID
  on Soccer(LeagueID)
go