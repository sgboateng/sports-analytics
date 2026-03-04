--create SportsAnalytics database:
use master
go

if db_id ('SportsAnalytics') is not null
drop database SportsAnalytics
go

create database SportsAnalytics
go