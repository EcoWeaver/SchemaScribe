import json
import time

import requests


def ground_entities(entities: list[str], service: list[str] | None):
    SEARCH_URL = "https://terminology.services.base4nfdi.de/api-gateway/search"

    params: dict[str, str | set[str]] = {}
    if service is not None:
        params["database"] = set(service)

    # params["display"] = "iri,label,source"

    for current_entity in entities:
        params["query"] = current_entity
        print("current params: ")
        print(params)

        print("\nstarting request ...")
        response = requests.get(SEARCH_URL, params=params)
        # TODO: throws exception if something goes wrong
        # what type? ---> userError?
        response.raise_for_status()

        print("Status Code:", response.status_code)
        print("Content-Type:", response.headers.get("Content-Type"))
        print("Tatsächliche URL:", response.url)

        result = response.json()
        with open(
            f"ts4nfdi_test_{params['query']}.json", "w", encoding="utf-8"
        ) as file:
            json.dump(result, file, indent=4, ensure_ascii=False)

        print(f"results for {params['query']} as json: ")
        # print(json.dumps(result, indent=2, ensure_ascii=False))

        time.sleep(1)  # dont know what the exact rate limits are, so lets be cautious


def get_available_databases() -> list[str]:
    # fetch the available database vendors
    raw_result = requests.get(
        "https://terminology.services.base4nfdi.de/api-gateway/config/databases",
        timeout=30,
    )

    # TODO: how should we handle this?
    raw_result.raise_for_status()

    database_choices = {entry["name"]: entry["type"] for entry in raw_result.json()}
    return sorted(set(database_choices) | set(database_choices.values()))
