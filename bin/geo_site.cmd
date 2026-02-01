@echo off
REM Claude skill entrypoint (Windows)
REM Usage example:
REM   geosite --base-url https://builderstream.info/ --repo-path D:\Project_GEO\00_geo_site_skill\target_sites\bs-landingpage2

cd /d %~dp0\..
python -m src.cli audit %*
