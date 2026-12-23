# toposoid-common-table-recognition-web
This is a WEB API that works as a microservice within the Toposoid project.
Toposoid is a knowledge base construction platform.(see [Toposoid　Root Project](https://github.com/toposoid/toposoid.git))
This microservice is responsible for vectorizing data for table-data recognition. outputs the result in JSON.

[![Test And Build](https://github.com/toposoid/toposoid-common-table-recognition-web/actions/workflows/action-main.yml/badge.svg)](https://github.com/toposoid/toposoid-common-table-recognition-web/actions/workflows/action-main.yml)

## Dependency in toposoid Project

## Requirements
* Docker version 29.4.x, or later
* docker-compose version 5.1.x

## Recommended Environment For Standalone
* Required: at least 4.75G of HDD(Docker Image Size)

## Setup For Standalone
```bssh
docker compose up
```

The first startup takes a long time until docker pull finishes.
## Usage
- Execute the following on the Docker host.
```bash
TOKEN=$(docker exec -it $(docker ps --format '{{.ID}}\t{{.Image}}' | awk '$2 ~ /toposoid-common-table-recognition-web/ {print $1}') bash -c "cd /app/toposoid-common-table-recognition-web && ./get_test_token.sh") && curl -X POST -H "Content-Type: application/json" -H 'X_TOPOSOID_TRANSVERSAL_STATE: {"userId":"ossuser", "username":"guest", "roleId":0, "csrfToken":"'$TOKEN'"}' -d '{
"url": "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040292480&fileKind=1"
}' http://localhost:9019/getFeatureVector
```
* ref. http://localhost:9019/docs

## Output
```json
```

## Note
* This microservice uses 9019 as the default port.

## License
This program is offered under a commercial and under the AGPL license.
For commercial licensing, contact us at https://toposoid.com/contact.  For AGPL licensing, see below.

AGPL licensing:
This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

## Author
* Makoto Kubodera([Linked Ideal LLC.](https://linked-ideal.com/))

Thank you!
