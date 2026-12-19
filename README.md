# AI Agent Workflows

This repository tracks all the skills I've personally created to have my AI agents automate routine tasks across coding, writing, job applications and schoolwork. Attaching these skills onto my AI agent gives them context about a particular task and teaches them to complete it with the specifications that I want. The `zips/` directory contins a ZIP file of each skill, which you can upload onto your MCP client (Claude, ChatGPT, Cursor, etc). This repository also includes workflows, which are chains of multiple skills that the agent executes without a human-in-the-loop. 

<div align="center">

![Python](https://img.shields.io/badge/Python-FFD43B?style=for-the-badge&logo=python&logoColor=blue) ![Git](https://img.shields.io/badge/GIT-E44C30?style=for-the-badge&logo=git&logoColor=white) ![Visual Studio Code](https://img.shields.io/badge/Visual_Studio_Code-0078D4?style=for-the-badge&logo=visual%20studio%20code&logoColor=white) ![Claude](https://img.shields.io/badge/Claude-D97757?style=for-the-badge&logo=claude&logoColor=white)

</div>

## Skills and Workflows

<table border="1">
  <tr>
    <th>Category</th>
    <th>Skills</th>
  </tr>
  <tr>
    <td>Coding</td>
    <td><code>create-readme</code>, <code>open-pr</code>, <code>write-commits</code>, <code>write-issue</code></td>
  </tr>
  <tr>
    <td>Learning</td>
    <td><code>summarize-cs-128-lessons</code>, <code>summarize-videos</code></td>
  </tr>
  <tr>
    <td>General</td>
    <td><code>create-skill</code>, <code>create-spreadsheet</code>, <code>deep-summary</code>, <code>executive-summary</code></td>
  </tr>
  <tr>
    <td>Resume</td>
    <td><code>fill-application</code>, <code>find-jobs</code>, <code>tailor-resume</code></td>
  </tr>
</table>

<br> 

<table border="1">
  <tr>
    <th>Workflow</th>
    <th>Description</th>
  </tr>
  <tr>
    <td><code>auto-apply</code></td>
    <td>This workflow finds new jobs, tailors a resume to each one, fills out the applications, and tracks what was applied to</td>
  </tr>
</table>

## Getting Started

**1. Install the tools**

You need Python 3.10 or newer, Git, and an AI agent that can run commands, such as Claude or ChatGPT. Most skills will require you to enable computer use for your AI agent. Some skills also require you to install python dependencies for the agent to run scripts, whichc an be found in the skill's `requirement.txt`

**2. Clone the repository**

```bash
git clone https://github.com/Raghavsk24/ai-agent-workflows.git
cd ai-agent-workflows
```

**3. Add a skill to your agent**

Copy a skill folder from `skills/` into your agent's skills folder. The `zips/` folder holds one ZIP per skill and workflow. You can directly upload your the skill's zip file onto Claude or ChatGPT.


**4. Run a skill or the workflow**

Ask your agent to use a skill by name, or start the workflow:

```
Run the deep-summary skill in skills/general/deep-summary and post a summary of my research paper. 
Run the workflow in WORKFLOW.md.
```
