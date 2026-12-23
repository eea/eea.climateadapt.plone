from Missing import MV

# from eea.climateadapt.translation.utils import get_current_language
from plone.app.contenttypes.behaviors.leadimage import ILeadImage
from plone.app.theming.transform import _Cache
from plone.restapi.deserializer import json_body
from plone.restapi.serializer.summary import (
    DEFAULT_METADATA_FIELDS,
    NON_METADATA_ATTRIBUTES,
)
from Products.CMFCore.utils import getToolByName
from Products.PluginIndexes.common import safe_callable
from zope.globalrequest import getRequest
from zope.schema.vocabulary import SimpleTerm
from zope.site.hooks import getSite

# from eea.climateadapt.translation.utils import get_current_language

# import pdb; pdb.set_trace()
ILeadImage["image_caption"].title = unicode("Lead image copyright information")

ILeadImage["image_caption"].title = unicode("Lead image copyright information")
IEventBasic["start"].description = unicode(
    "Date and Time, when the event begins. (When editing an event, "
    "the displayed date and time here is adjusted to your local timezone. "
    "Be careful, as changes may shift the event date and time if it was "
    "originally set in a different timezone)"
)
IEventBasic["end"].description = unicode(
    "Date and Time, when the event ends. (When editing an event, "
    "the displayed date and time here is adjusted to your local timezone. "
    "Be careful, as changes may shift the event date and time if it was "
    "originally set in a different timezone)"
)


# https://github.com/plone/plone.restapi/blob/7.x.x/src/plone/restapi/serializer/summary.py#L72
# Refs #162035 - Make internal ZCatalog compatible with Plone 6
# def metadata_fields(self):
#     # The override is based on
#     # https://github.com/plone/plone.restapi/blob/master/src/plone/restapi/serializer/summary.py
#     # keeping the 7.x.x DEFAULT_METADATA_FIELDS and NON_METADATA_ATTRIBUTES
#     query = self.request.form
#     if not query:
#         # maybe its a POST request
#         query = json_body(self.request)
#     additional_metadata_fields = query.get("metadata_fields", [])
#     if not isinstance(additional_metadata_fields, list):
#         additional_metadata_fields = [additional_metadata_fields]
#     additional_metadata_fields = set(additional_metadata_fields)
#
#     if "_all" in additional_metadata_fields:
#         fields_cache = self.request.get("_summary_fields_cache", None)
#         if fields_cache is None:
#             catalog = getToolByName(self.context, "portal_catalog")
#             fields_cache = set(catalog.schema()) | NON_METADATA_ATTRIBUTES
#             self.request.set("_summary_fields_cache", fields_cache)
#         additional_metadata_fields = fields_cache
#     image_metadata_fields = set(["image_field", "image_scales"])
#
#     return DEFAULT_METADATA_FIELDS | additional_metadata_fields | image_metadata_fields


# Refs #248978
# def getTerm(self, userid):
#     try:
#         token = userid.encode("utf-8")
#     except:
#         token = userid
#
#     fullname = userid
#     user = self._users.getUserById(userid, None)
#     if user:
#         fullname = user.getProperty("fullname", None) or userid
#
#     return SimpleTerm(userid, token, fullname)


THREE_SECONDS = 3000


# def patched_modified_since(self, since, offset=THREE_SECONDS):
#     # __import__('pdb').set_trace()
#     res = self._old__modified_since(since, offset)
#     # print("Is modified", res, since, offset)
#     return res


# def patched_addCreator(self, creator=None):
#     if len(self.creators) > 0:
#         # do not add creator if one is already set
#         return
#     return self._old_addCreator(creator)


# def patched_recordify(self, object):
#     """turns an object into a record tuple"""
#     record = []
#     # the unique id is always the first element
#     for x in self.names:
#         attr = getattr(object, x, MV)
#         if getattr(attr, "_p_jar", None):  # the patch
#             record.append(None)
#             continue
#         if attr is not MV and safe_callable(attr):
#             attr = attr()
#         record.append(attr)
#     return tuple(record)
