#!/usr/bin/env python
# -*- coding: utf-8 -*-

import re
from docutils import nodes
from docutils.parsers.rst import directives, Directive
from sphinx.locale import __
from sphinx.util import logging

logger = logging.getLogger(__name__)


def get_size(d, key):
    if key not in d:
        return None
    m = re.fullmatch(r"(\d+)(%|px)?", d[key])
    if not m:
        raise ValueError("invalid size %r" % d[key])
    return int(m.group(1)), m.group(2) or "px"


def css(d):
    return "; ".join(sorted("%s: %s" % kv for kv in d.items()))


class peertube(nodes.Admonition, nodes.Element):
    pass


def visit_peertube_node(self, node):
    # HTML can display the video inline, so preserve the responsive iframe.
    instance = node["instance"] or self.config.peertube_instance
    aspect = node["aspect"]
    width = node["width"]
    height = node["height"]

    if not instance:
        logger.warning(__("No peertube instance defined"))
        raise nodes.SkipNode()

    instance = instance.rstrip('/') + '/'

    if aspect is None:
        aspect = 16, 9

    style = {}

    if (height is None) and (width is None):
        style = {
            "width": "100%",
            "aspect-ratio": "%d/%d" % (aspect[0], aspect[1]),
        }
    else:
        if width is None:
            if height is None:
                width = 560, "px"
            else:
                width = height[0] * aspect[0] / aspect[1], "px"
        if height is None:
            height = width[0] * aspect[1] / aspect[0], "px"
        style = {
            "width": "%d%s" % width,
            "height": "%d%s" % (height[0], height[1]),
        }
    attrs = {
        "src": instance + "videos/embed/%s?peertubeLink=0&title=0&warningTitle=0" % node["id"],
        "style": css(style),
    }
    attrs["allowfullscreen"] = "true"
    div_attrs = {
        "CLASS": "peertube_wrapper",
    }
    self.body.append(self.starttag(node, "div", **div_attrs))
    self.body.append(self.starttag(node, "iframe", **attrs))
    self.body.append("</iframe></div>")
    raise nodes.SkipNode()


def depart_peertube_node(self, node):
    pass


def visit_peertube_node_admonition(self, node):
    # Other formats cannot embed PeerTube; reuse the standard See Also
    # admonition and resolve its link when the builder configuration is known.
    instance = node["instance"] or self.config.peertube_instance

    if not instance:
        logger.warning(__("No peertube instance defined"))
        raise nodes.SkipNode()

    instance = instance.rstrip('/') + '/'
    for reference in node.findall(nodes.reference):
        reference["refuri"] = instance + "videos/watch/%s" % node["id"]
        break
    self.visit_admonition(node)


def depart_peertube_node_admonition(self, node):
    self.depart_admonition(node)


class PeerTube(Directive):
    has_content = True
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = False
    option_spec = {
        "instance": directives.unchanged,
        "width": directives.unchanged,
        "height": directives.unchanged,
        "aspect": directives.unchanged,
    }

    def run(self):
        instance = self.options.get("instance")
        if "aspect" in self.options:
            aspect = self.options.get("aspect")
            m = re.fullmatch(r"(\d+):(\d+)", aspect)
            if m is None:
                raise ValueError("invalid aspect ratio %r" % aspect)
            aspect = tuple(int(x) for x in m.groups())
        else:
            aspect = None
        width = get_size(self.options, "width")
        height = get_size(self.options, "height")
        video = peertube(id=self.arguments[0], instance=instance, aspect=aspect, width=width, height=height)
        # Keep the fallback output as a regular admonition so all non-HTML
        # builders use their native admonition rendering.
        video["classes"] = ["seealso"]
        video += nodes.title(text=str(__("See also")))
        paragraph = nodes.paragraph()
        paragraph += nodes.reference(text=str(__("Watch the video")))
        video += paragraph
        return [video]


_NODE_VISITORS = {
    'html': (visit_peertube_node, depart_peertube_node),
    'epub': (visit_peertube_node_admonition, depart_peertube_node_admonition),
    'latex': (visit_peertube_node_admonition, depart_peertube_node_admonition),
    'man': (visit_peertube_node_admonition, depart_peertube_node_admonition),
    'texinfo': (visit_peertube_node_admonition, depart_peertube_node_admonition),
    'text': (visit_peertube_node_admonition, depart_peertube_node_admonition)
}


def setup(app):
    app.add_node(peertube, **_NODE_VISITORS)
    app.add_directive("peertube", PeerTube)
    app.add_config_value('peertube_instance', "", 'html', [str])
    return {
        'parallel_read_safe': True,
        'parallel_write_safe': True,
    }
