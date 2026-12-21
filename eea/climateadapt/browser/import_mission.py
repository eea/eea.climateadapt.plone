import logging
import os
import re

from pkg_resources import resource_filename
from plone.api.content import create
from plone.namedfile.file import NamedBlobFile, get_contenttype
from plone.protect.interfaces import IDisableCSRFProtection
from Products.Five.browser import BrowserView
from zope.interface import alsoProvides


logger = logging.getLogger("eea.climateadapt")


def is_mission_reporting_question_title(title):
    """Return True for reporting question folders such as Q3.1.1.16."""
    return re.match(r"^Q\d", title or "") is not None


def clean(text):
    return text.replace("&", "")


class MissionSigImporter(BrowserView):
    """Import signatories from zip"""

    def parse_top_level_folder(self, folder_name):
        # Extract the last number and the title from the folder name
        match = re.match(r"(.*) (\d+)$", folder_name)

        if match:
            title = match.group(1)
            number = match.group(2)
            return title, number

        return None, None

    def traverse_and_import(self, base_path):
        struct = []
        lift = None

        top_level_folder = None
        for root, dirs, _files in os.walk(base_path):
            if root == base_path:
                continue

            relative_path = os.path.relpath(root, base_path)

            if relative_path.count(os.sep) == 0:
                top_level_folder = relative_path
                title, number = self.parse_top_level_folder(top_level_folder)
                lift = {"id": number, "title": title, "children": []}
                struct.append(lift)

                for name in dirs:
                    dirname = os.path.join(root, name)
                    if os.path.isdir(dirname):
                        files = []
                        for f in os.listdir(dirname):
                            fpath = os.path.join(dirname, f)
                            if os.path.isfile(fpath):
                                fd = open(fpath, "rb")
                                files.append([f, fd])
                        lift["children"].append({"id": name, "files": files})

        # pprint(struct)

        for bundle in struct:
            top_level_object = create(
                container=self.context,
                type="mission_signatory_profile",
                id=bundle["id"],
                title=bundle["title"],
            )
            logger.info("Created sig profile: %s", top_level_object.absolute_url())

            for dir_info in bundle["children"]:
                folder_object = create(
                    container=top_level_object,
                    type="Folder",
                    id=dir_info["id"],
                    title=dir_info["id"],
                )
                if is_mission_reporting_question_title(folder_object.title):
                    folder_object.exclude_from_nav = True
                    folder_object.seo_noindex = True
                    folder_object.reindexObject(
                        idxs=["exclude_from_nav", "seo_noindex"]
                    )
                logger.info("Created %s", folder_object.absolute_url())

                for child in dir_info["files"]:
                    _id, fd = child
                    ct = get_contenttype(filename=_id)
                    file = NamedBlobFile(data=fd.read(), contentType=ct, filename=_id)
                    fd.close()
                    file_object = create(
                        type="File",
                        id=clean(_id),
                        title=_id,
                        container=folder_object,
                        file=file,
                    )

                    logger.info("Created %s", file_object.absolute_url())

        # raise ValueError

    def __call__(self):
        alsoProvides(self.request, IDisableCSRFProtection)
        fpath = resource_filename("eea.climateadapt.browser", "data/2024")
        self.traverse_and_import(fpath)
        return "ok"
