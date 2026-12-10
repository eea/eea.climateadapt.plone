import logging

from urllib.parse import quote, urlsplit
from Acquisition import aq_parent
from collections import defaultdict
from plone.restapi.interfaces import IExpandableElement, ISerializeToJson
from zope.component import adapter, queryMultiAdapter
from zope.interface import Interface, implementer

from eea.climateadapt.behaviors.mission_signatory_profile import (
    IMissionSignatoryProfile,
)
from eea.climateadapt.fetch import fetch_json
# from pkg_resources import resource_filename
# import csv

logger = logging.getLogger("eea.climateadapt")

DISCODATA_VERSION = "v2r1"
DISCODATA_PATH = "MissionOnAdaptation_SignatoryReporting"


def getDiscodataUrlsByVersion(
    version=DISCODATA_VERSION, language="en", profile_id=None
):
    profile_id = (
        quote(str(profile_id), safe="") if profile_id is not None else "__PROFILE_ID__"
    )
    return {
        key: url.replace("__DISCODATA_VERSION__", version)
        .replace("__LANGUAGE__", quote(language, safe=""))
        .replace("__PROFILE_ID__", profile_id)
        for key, url in DISCODATA_URLS_TEMPLATES.items()
    }


DISCODATA_URLS_TEMPLATES = {
    "governance": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Governance_Template_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "assessment_text": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Assessment_Template_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "assessment_factors": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Assessment_Template_Factors_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "assessment_risks": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Assessment_Template_Climate_Risk_Assessments_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "assessment_hazards_sectors": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Assessment_Template_Hazards_Sectors_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "action_text": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Action_Template_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "action_actions": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Action_Template_Actions_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "action_hazards": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Action_Template_Climate_Hazards_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "action_sectors": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Action_Template_Sectors_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "action_benefits": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Action_Template_Co_Benefits_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "planning_titles": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Planning_Template_Adaptation_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "planning_goals": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Planning_Template_Adaptation_Goals_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "planning_goals_hazard": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Planning_Template_Adaptation_Goals_Climate_Hazards_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "planning_climate_action": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Planning_Template_Climate_Action_Plan_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "planning_climate_action_sectors": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Planning_Template_Climate_Action_Plan_Sectors_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "tabs_labels": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Tabs_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "footer_text": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_Footer_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
    "general_text": "https://discodata.eea.europa.eu/sql?query=SELECT%20TOP%2010000%20%2A%2C%20CASE%20WHEN%20Language%20%3D%20%27en%27%20THEN%201%20ELSE%200%20END%20AS%20language_priority%20FROM%20%5B"
    + DISCODATA_PATH
    + "%5D.%5B__DISCODATA_VERSION__%5D.%5Bv_General_Text%5D%20WHERE%20Language%20IN%20%28%27__LANGUAGE__%27%2C%27en%27%20%29%20AND%20ID%3D__PROFILE_ID__%20ORDER%20BY%20language_priority%20ASC&p=1&nrOfHits=10000",
}


# DISCODATA_URLS = getDiscodataUrlsByVersion()

# DISCODATA_BETA_URLS = {
#     key: url.replace(DISCODATA_VERSION, "v2").replace(
#         "MissionOnAdaptation", "MissionOnAdaptation_SignatoryReporting"
#     )
#     for key, url in DISCODATA_URLS.items()
# }

SIGN_PROFILE_HEADER_IMAGE_PATH = "/cca/en/eu-adaptation/adaptation-context/eu-mission-on-adaptation/signatory-reporting/sig-profile-header.jpeg"


def fetch_discodata_json(url):
    """One discodata report, cached.

    This runs 17 times per @missionsignatoryprofile request, and the reports are
    template text that changes a few times a year, so the cache in
    eea.climateadapt.fetch is what keeps the page off the critical path. The
    timeout matters just as much: an unbounded urlopen here was parking waitress
    worker threads and taking pods down through the /ok probe.
    """

    data = fetch_json(url)
    if data is None:
        return []
    return data.get("results", [])


def filter_by_profile_id(data, profile_id):
    if not data:
        return []

    language = data[0].get("Language")
    return [
        row
        for row in data
        if str(row.get("Id")) == str(profile_id)
        and row.get("Language") == language
    ]


def build_map(data, id_keys, value_key):
    result = defaultdict(list)
    language = data[0].get("Language") if data else None
    for row in data:
        if row.get("Language") != language:
            continue
        key = tuple(row.get(k) for k in id_keys)
        result[key].append(row.get(value_key))
    return dict(result)


def build_map_objects(data, id_keys, fields):
    result = defaultdict(list)
    language = data[0].get("Language") if data else None
    for row in data:
        if row.get("Language") != language:
            continue
        key = tuple(row.get(k) for k in id_keys)
        value = {field: row.get(field) for field in fields}
        result[key].append(value)
    return dict(result)


# def parse_csv(path):
#     try:
#         wf = resource_filename("eea.climateadapt", path)
#         with open(wf, newline="", encoding="utf-8-sig") as csvfile:
#             reader = csv.DictReader(csvfile)
#             # print(f"Headers: {reader.fieldnames}")
#             return [row for row in reader]
#     except Exception as e:
#         logger.error(f"Failed to parse CSV {path}: {e}")
#         return []


def get_planning_data(profile_id, data):
    planning_goals = filter_by_profile_id(
        fetch_discodata_json(data["planning_goals"]), profile_id
    )
    hazards_map = build_map(
        fetch_discodata_json(data["planning_goals_hazard"]),
        ["Id", "Adaptation_Goal_Id"],
        "Climate_Hazard",
    )

    planning_climate_action = filter_by_profile_id(
        fetch_discodata_json(data["planning_climate_action"]), profile_id
    )
    sectors_map = build_map_objects(
        fetch_discodata_json(data["planning_climate_action_sectors"]),
        ["Id", "Climate_Action_Plan_Id"],
        ["Sector", "Icon"],
    )

    for row in planning_goals:
        key = (row.get("Id"), row.get("Adaptation_Goal_Id"))
        row["Climate_Hazards"] = hazards_map.get(key, [])

    for row in planning_climate_action:
        key = (row.get("Id"), row.get("Climate_Action_Plan_Id"))
        row["Sectors"] = sectors_map.get(key, [])

    planning_climate_action.sort(
        key=lambda r: (r.get("Approval_Year") or 0),
        reverse=True,
    )

    return {
        "planning": {
            "planning_titles": filter_by_profile_id(
                fetch_discodata_json(data["planning_titles"]), profile_id
            ),
            "planning_goals": planning_goals,
            "planning_climate_action": planning_climate_action,
        }
    }


def get_assessment_data(profile_id, data):
    assessment_hazards = filter_by_profile_id(
        fetch_discodata_json(data["assessment_hazards_sectors"]), profile_id
    )
    assessment_risks = filter_by_profile_id(
        fetch_discodata_json(data["assessment_risks"]), profile_id
    )
    assessment_text = filter_by_profile_id(
        fetch_discodata_json(data["assessment_text"]), profile_id
    )
    assessment_factors = filter_by_profile_id(
        fetch_discodata_json(data["assessment_factors"]), profile_id
    )

    grouped = defaultdict(lambda: defaultdict(list))
    for row in assessment_hazards:
        category = row.get("Category")
        hazard = row.get("Hazard")
        sector = row.get("Sector")
        order = int(row.get("Order", 999))
        grouped[category][hazard].append((order, sector))

    assessment_hazards_sectors = []
    for category, hazards in sorted(grouped.items()):
        hazard_list = []
        for hazard, sectors in hazards.items():
            sorted_sectors = [s for _, s in sorted(sectors, key=lambda x: x[0])]
            hazard_list.append({"Hazard": hazard, "Sectors": sorted_sectors})
        assessment_hazards_sectors.append(
            {
                "Category": category,
                "Hazards": hazard_list,
            }
        )

    assessment_risks.sort(
        key=lambda r: (r.get("Year_Of_Publication") or 0),
        reverse=True,
    )

    return {
        "assessment": {
            "assessment_text": assessment_text,
            "assessment_factors": assessment_factors,
            "assessment_risks": assessment_risks,
            "assessment_hazards_sectors": assessment_hazards_sectors,
        }
    }


def get_action_data(profile_id, data):
    actions = filter_by_profile_id(
        fetch_discodata_json(data["action_actions"]), profile_id
    )
    hazards_map = build_map(
        fetch_discodata_json(data["action_hazards"]),
        ["Id", "Action_Id"],
        "Climate_Hazard",
    )
    sectors_map = build_map_objects(
        fetch_discodata_json(data["action_sectors"]),
        ["Id", "Action_Id"],
        ["Sector", "Icon"],
    )
    benefits_map = build_map(
        fetch_discodata_json(data["action_benefits"]),
        ["Id", "Action_Id"],
        "Co_Benefit",
    )

    for row in actions:
        key = (row.get("Id"), row.get("Action_Id"))
        row["Climate_Hazards"] = hazards_map.get(key, [])
        row["Sectors"] = sectors_map.get(key, [])
        row["Co_Benefits"] = benefits_map.get(key, [])

    return {
        "action": {
            "action_text": filter_by_profile_id(
                fetch_discodata_json(data["action_text"]), profile_id
            ),
            "actions": actions,
        }
    }


def get_governance_data(profile_id, data):
    logger.info("get_governance_data DISCODATA")
    logger.info(data["governance"])
    data = fetch_discodata_json(data["governance"])
    return {"governance": filter_by_profile_id(data, profile_id)}


def get_general_text_data(profile_id, data):
    data = fetch_discodata_json(data["general_text"])
    return {"general_text": filter_by_profile_id(data, profile_id)}


def get_tab_labels_data(_, data):
    try:
        rows = fetch_discodata_json(data["tabs_labels"])
        if rows:
            first_row = rows[0]

            # Preserve order as defined by SQL column order
            tab_labels = [
                {"key": key, "value": first_row[key]}
                for key in first_row
                if key != "language_priority"
            ]

            return {"tab_labels": tab_labels}
        return {}
    except Exception as e:
        logger.error(f"Failed to process tab labels: {e}")
        return {}


def get_footer_text_data(_, data):
    data = fetch_discodata_json(data["footer_text"])
    return {"footer_text": data[0]} if data else {}


def get_data_for_mission_signatory(
    profile_id,
    data=None,
):
    """Fetches data from DISCODATA."""
    if data is None:
        data = getDiscodataUrlsByVersion(profile_id=profile_id)

    data_sections = [
        get_governance_data,
        get_planning_data,
        get_assessment_data,
        get_action_data,
        get_general_text_data,
        get_tab_labels_data,
        get_footer_text_data,
    ]
    result = {}

    for section in data_sections:
        try:
            result.update(section(profile_id, data))
        except Exception as e:
            logger.warning(f"[Data Fetch] Failed: {e}")
    return result


@implementer(IExpandableElement)
@adapter(IMissionSignatoryProfile, Interface)
class MissionSignatoryProfile(object):
    """An expander that inserts the data of a mission signatory profile"""

    def __init__(self, context, request):
        self.context = context
        self.request = request

    def __call__(self, expand=False):
        version = DISCODATA_VERSION

        parent = aq_parent(self.context)
        if parent:
            version = getattr(parent, "discodata_version", DISCODATA_VERSION)

        if version is None:
            version = DISCODATA_VERSION

        context_url = urlsplit(self.context.absolute_url())
        path_segments = [segment for segment in context_url.path.split("/") if segment]
        language = path_segments[0] if path_segments else "en"
        profile_id = path_segments[-1] if path_segments else ""
        data = get_data_for_mission_signatory(
            profile_id, getDiscodataUrlsByVersion(version, language, profile_id)
        )
        # data = get_data_for_mission_signatory(profile_id, DISCODATA_BETA_URLS)

        banner = None
        try:
            banner = self.context.restrictedTraverse(SIGN_PROFILE_HEADER_IMAGE_PATH)
        except Exception:
            logger.warning("Could not find signatory profile banner image")
            pass

        if banner is not None:
            serializer = queryMultiAdapter((banner, self.request), ISerializeToJson)
            data["image"] = serializer()["image"]
            # data_beta["image"] = serializer()["image"]

        result = {
            "missionsignatoryprofile": {
                "@id": "{}/@missionsignatoryprofile".format(
                    self.context.absolute_url()
                ),
                "result": data,
                "result_beta": data,
            }
        }

        return result
