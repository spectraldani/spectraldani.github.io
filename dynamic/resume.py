from html import escape
from pathlib import PurePosixPath
from typing import NamedTuple, cast

from chef.html import parse_markdown
from chef.pages import Environment
from chef.pages.html import Html
from chef.pages.person import Person
from chef.references import parse_dict
from chef.util import FrozenDict

_EXTENSION_ = ".html"

# This will be set by the loader with the basic environment instance.
_BASIC_ENVIRONMENT_: Environment = globals()["_BASIC_ENVIRONMENT_"]


class CvEntry(NamedTuple):
    position: str
    title: str
    location: str
    dates: str
    description: list[str]

    def render(self) -> str:
        position, title, location, dates, details = self
        items = "".join(f"<li>{detail}</li>" for detail in details)
        return f"""
            <li>
                <table>
                <tr class="first-row">
                    <td><h3>{escape(title)}</h3></td>
                    <td>{escape(location)}</td>
                </tr>
                <tr class="second-row">
                    <td><h4>{escape(position)}</h4></td>
                    <td>{escape(dates)}</td>
                </tr>
                </table>
                <ul>{items}</ul>
            </li>
            """


class CvSkills(NamedTuple):
    skills: list[tuple[str, str]]

    def render(self) -> str:
        items = "".join(
            f"<li><div>{escape(skill)}</div><div>{escape(description)}</div></li>" for skill, description in self.skills
        )
        return f'<ul class="skills">{items}</ul>'


title = "Daniel Augusto de Souza"
education = [
    CvEntry(
        "University College London (UCL) advised by Prof. Marc Deisenroth",
        "Ph.D. in Computer Science",
        "London, UK",
        "Sep. 2021 - 2027",
        [
            "<strong>Research interests:</strong> deep Gaussian processes for compact manifolds; interpretability of DGP layers and physical priors, applications to climate problems.",
            "<strong>MSc project supervisor (student: Max Norman, 2023):</strong> on the use of inter-domain inducing variables in Gaussian processes to speed up the gridding of weather observations from sparse satellite observation tracks.",
        ],
    ),
    CvEntry(
        "Universidade Federal do Ceará (UFC) advised by Prof. João Paulo Pordeus and Prof. César Lincoln",
        "M.Sc. in Computer Science",
        "Fortaleza, Brazil",
        "Feb. 2018 - Sep. 2020",
        [
            "<strong>Dissertation:</strong> Contributions on latent projections for Gaussian process modeling",
            "<strong>Resulted in publication (AISTATS, 2021):</strong> Learning GPLVM with arbitrary kernels using the unscented transformation",
        ],
    ),
    CvEntry(
        "Universidade Federal do Ceará (UFC)",
        "B.Sc. in Computer Science",
        "Fortaleza, Brazil",
        "Apr. 2013 - Aug. 2017",
        [
            "Covered a broad range of courses in mathematics and theoretical computer science, including electives in formal logic, formal software verification, number theory, and neural networks.",
            "Awarded two research scholarships by the CAPES Foundation. Teaching assistant for Introduction to Logic and Theory of Computation.",
        ],
    ),
    CvEntry(
        "Western Washington University (WWU)",
        "Undergraduate international exchange",
        "Bellingham, US",
        "Fall 2015 - Spring 2016",
        [
            "Awarded by the Brazil Scientific Mobility Program with funding from the Federal Government of Brazil.",
            "Took classes in robotics, embedded AI programming, abstract algebra, and graph theory.",
        ],
    ),
]
experience = [
    CvEntry(
        "Microsoft Research",
        "Senior Research SDE",
        "Cambridge, UK",
        "Apr. 2026 - Now",
        ["Part of the core engineering team at the AI for Science division."],
    ),
    CvEntry(
        "Meta",
        "Software Engineer Intern, PhD",
        "London, UK",
        "Jun. 2025 - Sep. 2025",
        ["Worked on a machine learning project in the lookalike audience team at Meta London's ad targeting division."],
    ),
    CvEntry(
        "Matterhorn Studio",
        "Machine Learning Lead",
        "Oxford, UK",
        "Jun. 2022 - May 2025",
        [
            "A startup focused on democratizing material discovery using Bayesian optimization.",
            "As part of the founding team, I developed a custom Bayesian optimisation algorithm for their specific manufacturing process for a world-leading producer of after-glow material.",
        ],
    ),
    CvEntry(
        "Dell LEAD",
        "AI Programmer",
        "Fortaleza, Brazil",
        "Jun. 2021 - Oct. 2021",
        ["Worked on a whole-chat textual time series classification project for Dell Support."],
    ),
    CvEntry(
        "Delfos Intelligent Maintenance",
        "Graduate part-time researcher",
        "Fortaleza, Brazil",
        "May 2019 - Sep. 2020",
        [
            "Joint project between Universidade Federal do Ceará, Delfos Intelligent Maintenance and Fundação ASTEF. Funded by Delfos Intelligent Maintenance.",
            "Researched machine learning models for fault detection and process monitoring for wind turbines and hydroelectric plants.",
        ],
    ),
    CvEntry(
        "GreenMile LLC",
        "Junior Software Engineer",
        "Fortaleza, Brazil",
        "Aug. 2017 - Sep. 2018",
        [
            "Worked on the DevOps team, developing and maintaining internal tools for product support and software delivery in Python, Node.JS and React. After being transferred to the Architecture and Microservices team, I focused on dockerizing old microservices and setting them up on Amazon's ECS.",
            "Alongside these projects, I developed a Bayesian regression model and implemented it as a microservice in Java and Stan.",
        ],
    ),
    CvEntry(
        "Deals Only WebStore",
        "Summer Intern",
        "Bellingham, US",
        "Jun. 2016 - Jul. 2016",
        [
            "Refactored and optimized legacy PHP and Javascript code related to the shop front-end and internal staff tooling."
        ],
    ),
    CvEntry(
        "LOGIA (Group of Logic and Artificial Intelligence) advised by Prof. Carlos Brito",
        "Undergraduate research assistant (Universidade Federal do Ceará)",
        "Fortaleza, Brazil",
        "Sep. 2013 - Sep. 2015",
        [
            "Researched Shannon's classical information theory and how it applies to physical systems.",
            "After this first project, our focus shifted to connections between kinds of typed lambda calculi and logic systems, and how proof assistants can help mathematicians and computer scientists.",
        ],
    ),
]
skills = CvSkills(
    [
        ("Programming", "Python, Java, Kotlin, Javascript, C/C++ (Linux), C#, SQL, Docker, Git, Bash."),
        ("Packages", "TensorFlow, BoTorch, PyTorch, HuggingFace Transformers, Stan."),
        ("Languages", "Portuguese (native), English (proficient, TOEFL iBT: 110/120), Japanese (basic)"),
    ]
)

# Publications
me = cast(Person, _BASIC_ENVIRONMENT_[PurePosixPath("/people/me")][0])
pub_entries = tuple(
    parse_dict(node.metadata)
    for node in _BASIC_ENVIRONMENT_[PurePosixPath("/pubs")]
    if node.key.parent == PurePosixPath("/pubs")
)
publications_entries = []
for entry in sorted(pub_entries, key=lambda p: p.date, reverse=True):
    if not entry.show_resume:
        continue

    author_str = ", ".join(f"<b>{author!s}</b>" if me.is_named(author) else str(author) for author in entry.author)

    match entry.type:
        case "article":
            published_in = f"<li>In journal: <strong>{escape(str(entry.journal))}</strong></li>"
        case "inproceedings":
            published_in = f"<li>In proceedings: <strong>{escape(str(entry.booktitle))}</strong></li>"
        case "workshop":
            published_in = f"<li>Presented at: <strong>{escape(str(entry.booktitle))}</strong></li>"
        case _:
            published_in = ""

    if entry.short_description:
        short_description = "".join(parse_markdown(f"<li>{desc}</li>") for desc in entry.short_description)
    else:
        short_description = ""

    publications_entries.append(
        f"""
        <li>
            <table>
            <tr class="first-row">
                <td><h3>{escape(str(entry.title))}</h3></td>
                <td></td>
            </tr>
            <tr class="second-row">
                <td><h4>Authors: {author_str}</h4></td>
                <td>{entry.date.to_date():%b %Y}</td>
            </tr>
            </table>
            <ul>{published_in}{short_description}</ul>
        </li>
        """
    )

body = f"""\
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title}</title>
    <meta property="og:title" content="{title}">
    <meta property="og:type" content="website">
    <meta content="https://spectral.space/icon/favicon-200x200.jpg" property="og:image" />

    <link rel="apple-touch-icon" sizes="180x180" href="/icon/apple-touch-icon.png">
    <link rel="icon" type="image/png" sizes="32x32" href="/icon/favicon-32x32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/icon/favicon-16x16.png">

    <link rel="stylesheet" type="text/css" href="/assets/css/index.css">
    <link rel="stylesheet" type="text/css" href="/assets/css/resume.css">
</head>
<body>
    <main class="resume">
        <header>
            <h1>{title}</h1>
            <div>London, UK</div>
            <div class="icons">
                <a href="mailto:dani@spectral.space" target="_blank" title="Send email">
                    <dani-icon name="email" library="socials" viewbox="512"></dani-icon>
                    dani@spectral.space
                </a>
                <div class="border"></div>
                <a href="https://spectral.space" target="_blank" title="Open webpage">
                    <dani-icon name="webhome" library="socials" viewbox="512"></dani-icon>
                    spectral.space
                </a>
                <div class="border"></div>
                <a href="https://github.com/spectraldani" target="_blank" title="Open GitHub">
                    <dani-icon name="github-box" library="socials" viewbox="512"></dani-icon>
                    spectraldani
                </a>
                <div class="border"></div>
                <a href="https://www.linkedin.com/in/ramosmd" target="_blank" title="Open LinkedIn">
                    <dani-icon name="linkedin-box" library="socials" viewbox="512"></dani-icon>
                    ramosmd
                </a>
            </div>
        </header>
        <section aria-labelledby="skills">
            <h2 id="skills">Skills</h2>
            {skills.render()}
        </section>
        <section aria-labelledby="education">
            <h2 id="education">Education</h2>
            <ul>{"".join(entry.render() for entry in education)}</ul>
        </section>
        <section aria-labelledby="experience">
            <h2 id="experience">Experience</h2>
            <ul>{"".join(entry.render() for entry in experience)}</ul>
        </section>
        <section aria-labelledby="publications">
            <h2 id="publications">Selected Publications</h2>
            <ul>{"".join(publications_entries)}</ul>
        </section>
    </main>
</body>
</html>
"""

html_node, extra_nodes = Html.load(_BASIC_ENVIRONMENT_, PurePosixPath("/@resume"), FrozenDict(), body)

_EXTRA_NODES_ = tuple(extra_nodes)
_DEPENDENCIES_ = frozenset({PurePosixPath("/pubs"), *html_node.dependencies})


def _RENDER_(environment: Environment) -> str:
    return html_node.render(environment)
