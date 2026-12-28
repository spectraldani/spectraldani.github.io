from bs4 import Tag

from chef.components.icon import Icon
from chef.pages import Environment
from chef.references.entry import BibEntry

__all__ = ["description_string", "render_icons"]


def description_string(entry: BibEntry, *, include_authors: bool = False, include_year: bool = False) -> str:
    match entry.type:
        case "inproceedings" | "workshop":
            description_string = f"In: {entry.booktitle}"
        case "article":
            description_string = f"In: {entry.journal}"
            match (entry.volume, entry.issue):
                case (volume, issue) if volume and issue:
                    description_string += f" {volume}.{issue}"
                case (volume, None) if volume:
                    description_string += f" {volume}"
                case (None, None):
                    pass
                case _:
                    raise Exception(f"Unexpected combination of volume and issue: {entry.volume!r}, {entry.issue!r}")
        case "mathesis" | "phdthesis":
            if entry.type == "mathesis":
                description_string = "M.Sc. thesis. "
            else:
                description_string = "Ph.D. thesis. "

            supervisors = entry.supervisor
            if len(supervisors) == 1:
                supervisor = supervisors[0]
                description_string += f"Supervised by {supervisor.western()}"
            else:
                description_string += "Jointly supervised by: "
                description_string += ", ".join(supervisor.western() for supervisor in supervisors)

            description_string += ". "
            description_string += str(entry.institution)
        case "misc":
            description_string = ""
        case _:
            raise Exception(f"Unknown entry type: {entry.type}")

    if include_authors:
        match len(entry.author):
            case 1 | 2 | 3:
                authors = ", ".join(author.western() for author in entry.author)
            case _:
                authors = f"{entry.author[0].western()} et al"
        description_string = f"{authors}. {description_string}"

    if include_year:
        description_string = f"{description_string} ({entry.date.year})"
    return description_string


def render_icons(environment: Environment, holder_tag: Tag, entry: BibEntry, *, expanded: bool = False):

    def render_icon(name, href, title, label):
        if not expanded:
            holder_tag.append(Icon(name, "publication", href, title, label).render(environment))
        else:
            link_tag = holder_tag.new_tag("a", href=href)
            icon_tag = Icon(name, "publication").render(environment)
            text_node = holder_tag.new_string(title)
            link_tag.append(icon_tag)
            link_tag.append(text_node)
            holder_tag.append(link_tag)

    if entry.url is not None or entry.doi is not None:
        if entry.url:
            external_url = entry.url
        else:
            assert entry.doi is not None
            external_url = "https://doi.org/" + entry.doi

        if external_url.endswith(".pdf"):
            render_icon("download", external_url, "Download", "Download paper")
        else:
            render_icon("external", external_url, "URL", "Go to external location")

    if entry.arxiv:
        link = "https://arxiv.org/abs/" + entry.arxiv
        render_icon("arxiv", link, "arXiv.org", "Go to paper's arXiv page")

    if entry.github:
        link = entry.github
        render_icon("github", link, "Github", "Go to paper's GitHub page")
