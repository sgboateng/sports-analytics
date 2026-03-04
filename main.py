# main.py
# Import Services
from services.soccer_archival import SOCCERARCHIVALService
from services.nba_archival import NBAARCHIVALService

# Instantiate Services
soccer_archival_service = SOCCERARCHIVALService()

# Instantiate Services
soccer_archival_service = SOCCERARCHIVALService()
nba_archival_service = NBAARCHIVALService()


def main() -> None:

    # Print initializing statement
    print('\nInitializing Sports Analytics algorithm...\n')

    # Implement Web Extractor service - SOCCER
    soccer_archival_service.web_extractor_service()

    # Implement Web Extractor service - NBA
    nba_archival_service.web_extractor_service()

    # Print completion statement
    print('\nSports Analytics algorithm successfully implemented!...\n')


if __name__ == "__main__":
  main()