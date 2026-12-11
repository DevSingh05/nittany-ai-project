// Every label, heading and help text lives here. Numbers, dates, rule titles, citations
// and caveats are never written here. They come from the API.
// House rules for copy: no em dashes, no semicolons, and the word "safe" is never used.

export const content = {
  brand: 'LCRI-Ready',
  skip: 'Skip to main content',
  nav: {
    label: 'Main sections',
    home: 'Start here',
    lookup: 'Look up an address',
    system: 'Water system view',
    timeline: 'Timeline',
    how: 'How it works',
    about: 'About the data',
    upload: 'Your inventory',
  },

  titles: {
    home: 'LCRI-Ready',
    lookup: 'Look up an address',
    system: 'Water system view',
    timeline: 'Timeline',
    how: 'How it works',
    about: 'About the data',
    upload: 'Your inventory',
    missing: 'Page not found',
  },

  sceneNames: {
    street: 'Cutaway of a street with a water main and service lines',
    journey: 'Water travelling from the plant to a tap',
    pipe: 'Lead pipe and copper pipe in cross section',
    timeline: 'A road with milestones',
    lookup: 'A parent looking up a school on a phone',
    inspect: 'A crew inspecting a service line',
    empty: 'An empty result',
  },

  captions: {
    street:
      'What you are looking at: a cutaway of a street. The water main runs under the road. A thin service line branches off to each home and to the school. One line is called out because nobody has checked what it is made of.',
    journey:
      'What you are looking at: the path of drinking water, from the treatment plant to the main, along a service line and out of a tap. The question mark sits on the service line, the part nobody has checked yet.',
    pipe:
      'What you are looking at: two pipes cut open. One is lead and one is copper. An inventory records which material each service line is made of.',
    timeline:
      'What you are looking at: a road with a milestone for each date in the rules. The stop marked today shows where you are now.',
    lookup:
      'What you are looking at: a parent looking up a child\'s school on a phone and reading what the inventory records about it.',
    inspect:
      'What you are looking at: a crew inspecting a service line. An inspection is how an unknown material becomes a known one.',
    empty: 'What you are looking at: an empty result. Nothing matched.',
  },

  story: {
    kicker: 'Lead and Copper Rule Improvements, made readable',
    title: 'Most of the pipe is out of sight. Some of it is still unchecked.',
    lede:
      'Every home and school is joined to the water main by a service line. Water systems must keep an inventory of what those lines are made of. Where the material is unknown, someone has to go and look. LCRI-Ready helps with that.',
    ctaLookup: 'Look up a school or child care',
    ctaSystem: 'See the water system demo',
    liveHeading: 'The loaded inventory right now',
    liveLede: 'These numbers are read from the inventory the service loaded for this page.',
    liveLines: 'lines in the inventory',
    liveUnknown: 'percent with an unknown material',
    liveFirst: 'lines ranked inspect first',
    journeyHeading: 'The part nobody has checked',
    journeyBody:
      'Water leaves the plant and passes through the main. Then it enters the service line that runs to a building. In many places, the record for that last stretch is missing or has never been confirmed by looking.',
    pipeHeading: 'Why the material matters',
    pipeBody:
      'Old service lines can be made of lead. The rule asks every system to know which of its lines are lead, galvanized steel that may need replacement, or something else. This tool shows what an inventory records. It does not test water.',
    twoHeading: 'Two ways in',
    forParents: 'For parents and child care directors',
    forParentsBody:
      'Type the address of a school or child care. See what the inventory records, with its source and time, and send a polite request for confirmation.',
    forSystems: 'For small water systems',
    forSystemsBody:
      'Walk through your inventory, see which unknown lines to inspect first, and read the dates the rule sets, with a plan for this month.',
    inspectHeading: 'Looking is how unknown becomes known',
    inspectBody:
      'The ranking points a crew at the lines to inspect first. The crew decides what each line is. Only inspection or records can settle it.',
  },

  pageIntro: {
    lookup: 'Find out what the inventory says about a school or child care address.',
    system: 'Walk through a water system inventory in four short steps.',
    timeline: 'The dates the rule sets, counted from today.',
    how: 'Plain answers to four questions about lead service lines and this tool.',
    about: 'Where the data comes from and what is real or synthetic.',
    upload: 'Check your own inventory file and bring it into the demo.',
  },

  timeline: {
    lede:
      'Dates and statuses come from the compliance rules in the service. Each stop shows a rule, its date, how far away it is and whether the rule text has been confirmed.',
    today: 'Today',
    asOf: 'Dates counted from',
    roadLabel: 'Road to the compliance dates, in date order',
    noDated: 'The service returned no dated rules for this inventory.',
    undated: 'Rules without a date',
    waiting: 'Reading the rules from the service.',
  },

  how: {
    lede: 'Four short answers. Each one stands on its own.',
    q1: 'What is a lead service line?',
    a1: 'A service line is the small pipe that joins the water main in the street to a building. If that pipe is made of lead, or has a lead connector, it is a lead service line. Galvanized steel pipe can also be a concern when it sits downstream of lead, which the rule calls galvanized requiring replacement.',
    q2: 'Why do unknown lines matter?',
    a2: 'A line with an unknown material cannot be treated as not lead. The rule asks systems to resolve unknown lines. Until someone looks at a line or finds a record, nothing can be said about it.',
    q3: 'How is a ranking different from a finding?',
    a3: 'A finding is a statement about a rule or a recorded material and it comes from code that follows the rule. A ranking is a model score that orders unknown lines for inspection. It is not a finding about any line, and the model is shown on synthetic data only. The reasons beside each rank are the factors the model weighed.',
    q4: 'What is verified and what is not?',
    a4: 'Every rule carries a citation and a flag. A verified rule had its text read from a primary source. An unverified rule could not be confirmed, so no decision is made for it and it never shows as done.',
    ruleCount: (v: number, u: number) =>
      `In the checklist loaded now, ${v} ${v === 1 ? 'rule is' : 'rules are'} verified and ${u} ${u === 1 ? 'is' : 'are'} not.`,
    notWaterTest: 'An inventory record is not a water test.',
    next: 'Try it',
  },

  about: {
    lede: 'What this tool reads, where it comes from and what it cannot tell you.',
    nowHeading: 'The data on screen right now',
    nowType: 'Data type',
    nowSource: 'Source',
    nowFetched: 'Fetched',
    nowSystem: 'Water system',
    types: {
      synthetic: 'Synthetic. Generated with a known answer to test the tool. Not a real water system.',
      public_record: 'Real public data. A public inventory is not a determination for that system.',
      system_supplied: 'Supplied by you. Processed in memory and not stored by the service.',
    } as Record<string, string>,
    datasetsHeading: 'Datasets the service offers',
    datasetsNone: 'The service does not list public datasets yet. Only the synthetic sample and your own uploads are available.',
    realHeading: 'What is real and what is not',
    realBody:
      'The rule dates, citations and verified flags come from the compliance rules in the service. The sample inventory and the ranking model are synthetic. Nothing here has been tested on a real water system.',
    privacyHeading: 'What is stored',
    privacyBody:
      'Nothing. Searches run in your browser. Uploaded files are processed in memory for one request. Requests for confirmation are text for you to copy or open in your own email app.',
    limitsHeading: 'What this cannot tell you',
    limitsBody:
      'It cannot tell you about the water that comes out of any tap. For that you need a water test, which you can ask the utility or child care director about.',
  },

  missing: { body: 'There is nothing at this address.', home: 'Back to the start' },

  scenePlaceholder: 'Illustration coming soon.',

  banner: {
    synthetic: 'Synthetic demo data. Not a real water system.',
    stub: 'The service is running placeholder logic for part of this view. Results are for layout only.',
    publicLead: 'Real public data.',
    publicTail: 'A public inventory is not a determination for that system.',
    publicNoTime: 'Fetch time not reported',
    publicNoSource: 'Source not reported',
    supplied: 'Your uploaded inventory. It is processed in memory for each request and the service stores nothing.',
    loading: 'Loading data from the service.',
    partial: (shown: string, total: string) =>
      `This view holds ${shown} of the ${total} lines in the source inventory. An address that is not found here may still be in the full inventory.`,
  },

  hero: {
    kicker: 'Lead service lines, in plain view',
    title: 'What does the record say about this address?',
    lede:
      'Type the address of a school or child care. We read the loaded service line inventory and show only what it records, with its source and time. An inventory record is not a water test.',
    searchLabel: 'Address of a school or child care',
    searchPlaceholder: 'For example 12 Main St',
    searchButton: 'Search the inventory',
    hint: 'Searching happens in your browser over the loaded inventory. Nothing you type is sent or stored.',
    datasetLabel: 'Inventory in use',
    resultsHeading: 'Matching records',
    matchCount: (n: number, shown: number) =>
      n > shown ? `${n} records match. Showing the first ${shown}.` : `${n} ${n === 1 ? 'record matches' : 'records match'}.`,
    noMatchTitle: 'No record found for that address',
    partialNotFound: 'Only part of the source inventory is loaded here, so a missing address may still appear in the full inventory.',
    noMatchBody:
      'This inventory has no line at that address. That does not tell you anything about the water there. We do not guess. Ask the child care director or the water utility directly using the request below.',
    tooShort: 'Keep typing. Two or more characters are needed to search.',
    childcareBadge: 'Recorded as school or child care',
    verifiedYes: 'Material recorded as verified in the inventory',
    verifiedNo: 'Material not recorded as verified',
    sourceLabel: 'Record source',
    sourceNone: 'No source recorded',
    timeLabel: 'Inventory time',
    timeApi: 'Fetched',
    timeBrowser: 'Loaded in this browser',
    sidesLabel: 'Recorded by side',
    utility: 'Utility side',
    customer: 'Customer side',
    builtLabel: 'Year built',
    installLabel: 'Line installed',
    notRecorded: 'Not recorded',
    notAWaterTest:
      'This is what the inventory records. It is not a water test and it does not describe the water that comes out of any tap.',
    selectPrompt: 'Select a record to see what the inventory says.',
  },

  status: {
    lead: 'Recorded as lead',
    grr: 'Recorded as galvanized that may need replacement',
    non_lead: "Recorded as not lead by the system's inventory",
    unknown: 'Material unknown',
  },
  statusShort: {
    lead: 'Lead',
    grr: 'Galvanized, may need replacement',
    non_lead: 'Not lead per inventory',
    unknown: 'Unknown',
  },

  request: {
    heading: 'Ask for confirmation',
    help:
      'Edit this note, then copy it or open it in your email app. Nothing is sent from this page and nothing is stored.',
    label: 'Your request',
    copy: 'Copy the text',
    copied: 'Copied to your clipboard',
    copyFailed: 'Copy failed. Select the text and copy it by hand.',
    mailto: 'Open in your email app',
    subject: 'Service line material and tap test question',
    greeting: 'Hello,',
    asking: (address: string, statusText: string) =>
      `I am writing about ${address}. The service line inventory records it as: ${statusText}.`,
    ask1: 'Can you confirm whether the service line to this building has been confirmed by inspection or records, and what the confirmed material is?',
    ask2: 'Is a tap water test available for this building, and how can it be arranged?',
    closing: 'Thank you for your time.',
    notFoundIntro: (query: string) =>
      `I am writing about ${query}. I could not find this address in the service line inventory I looked at.`,
    notFoundAsk: 'Can you tell me whether this address is served and what is known about its service line material?',
  },

  tabs: {
    system: {
      title: 'Water system view',
      lede:
        'A guided walk through what a small system needs to do. Four steps, each from the loaded data and the rules in the service.',
      start: 'Start demo',
      restart: 'Start again',
      next: 'Next step',
      back: 'Back',
      progressLabel: 'Demo progress',
      stepOf: (i: number, n: number) => `Step ${i} of ${n}`,
      steps: [
        { key: 'load', title: 'Load data' },
        { key: 'inventory', title: 'Inventory summary' },
        { key: 'priority', title: 'Inspection priority' },
        { key: 'compliance', title: 'Compliance checklist' },
      ],
      stepAnnounce: (i: number, title: string) => `Step ${i}. ${title}.`,
    },
    load: {
      lede: 'Pick the inventory to work with. Nothing is changed and nothing is kept after you close the page.',
      system: 'Water system',
      lines: 'Lines in inventory',
      county: 'County',
      population: 'Population served',
      provenance: 'Data type',
      datasetLabel: 'Dataset',
      loadButton: 'Load this dataset',
      sampleButton: 'Load the synthetic sample',
      unavailableDatasets: 'The list of public datasets is not available from the service right now.',
      sampleHelp: 'The synthetic sample is generated with a known answer so the tool can be tested.',
    },
    inventory: {
      lede: 'Counts come from the inventory exactly as recorded. A line counts under the first of these that applies: lead, galvanized, unknown, not lead.',
      unknownHeading: 'Unknown lines',
      unknownLead: (pct: string) => `${pct} percent of lines have an unknown material on at least one side.`,
      unknownHelp:
        'Unknown lines are the work. The federal rule asks systems to resolve them, which is where the inspection ranking helps.',
      barLabel: 'Share of lines by recorded material',
      table: 'Counts by recorded material',
      colMaterial: 'Recorded material',
      colCount: 'Lines',
      colShare: 'Share',
      total: 'All lines',
    },
    priority: {
      lede:
        'Only unknown lines are ranked. The ranking says which to inspect first. It is not a finding about any line, and it makes no claim about accuracy on real data.',
      mapHeading: 'Street map of the inventory',
      mapHelp:
        'One mark per line, grouped by street. Odd house numbers sit above the street and even numbers below. Lines with an inspection priority are drawn by tier. Top priority lines carry a ring.',
      legend: {
        tier1: 'Inspect first',
        tier2: 'Inspect soon',
        tier3: 'Standard monitoring',
        lead: 'Recorded lead or galvanized',
        nonLead: 'Recorded not lead',
        unknownUnranked: 'Unknown, not ranked',
        childcare: 'School or child care',
      },
      mapAlt: (streets: number, lines: number) => `Map of ${lines} lines on ${streets} streets. A table of the top priority lines follows.`,
      listHeading: 'Inspect these first',
      listHelp: 'Reasons are the factors the model weighed for each line. They explain a ranking, not a result.',
      colRank: 'Rank',
      colAddress: 'Address',
      colTier: 'Tier',
      colRange: 'Priority score and range',
      colReasons: 'Reasons',
      tierNames: {
        tier_1_inspect_first: 'Tier 1, inspect first',
        tier_2_inspect_soon: 'Tier 2, inspect soon',
        tier_3_standard_monitoring: 'Tier 3, standard monitoring',
      } as Record<string, string>,
      rangeLabel: (p: string, lo: string, hi: string) => `${p} percent, range ${lo} to ${hi} percent`,
      rangeNote: 'Score is a ranking value. The range shows how uncertain it is.',
      noReasons: 'No factors reported for this line.',
      showAll: 'Show more lines',
      showFewer: 'Show fewer lines',
      noScores: 'There are no unknown lines to rank in this inventory.',
      childcareFlag: 'School or child care',
    },
    compliance: {
      lede:
        'Dates and statuses come from the compliance rules in the service. Each rule names its citation and whether its text was read from a primary source.',
      asOf: 'As of',
      verifiedLabel: 'Verified rule',
      verifiedHelp: 'Rule text confirmed from a primary source.',
      unverifiedLabel: 'Unverified rule',
      unverifiedHelp: 'The rule text could not be confirmed. No decision is made for it. Confirm it before relying on it.',
      citation: 'Citation',
      sourceLink: 'Read the source',
      action: 'What this asks for',
      due: 'Due',
      noDate: 'No date',
      inDays: (n: number) => (n === 1 ? 'in 1 day' : `in ${n} days`),
      overdueDays: (n: number) => (n === 1 ? '1 day overdue' : `${n} days overdue`),
      today: 'due today',
      statusNames: {
        met: 'Met',
        due: 'Due',
        overdue: 'Overdue',
        not_applicable: 'Not applicable',
        needs_info: 'Needs information',
        unverified_rule: 'Rule not verified',
      } as Record<string, string>,
      monthHeading: 'What to do this month',
      monthLede: 'Built from the findings above. The nearest dates and open items come first.',
      monthNone: 'No open items were found in the checklist.',
      monthRankFirst: (n: number) => `Start with the ${n} lines ranked inspect first.`,
      monthUnverified: (n: number) => `${n} ${n === 1 ? 'rule is' : 'rules are'} marked unverified. Confirm ${n === 1 ? 'it' : 'them'} with PA DEP before relying on the checklist.`,
      monthUnknown: (n: number, pct: string) => `Resolve unknown lines. ${n} lines (${pct} percent) have an unknown material.`,
      exportRisk: 'Download inspection priority (CSV)',
      exportFindings: 'Download checklist (CSV)',
      disclaimerHeading: 'Read this',
    },
    working: 'Working',
    retry: 'Try again',
  },

  upload: {
    heading: 'Bring your own inventory',
    lede:
      'Upload a CSV with one row per service line. The file is checked and processed in memory. The service stores nothing and your browser keeps it only while this page is open.',
    template: 'Download the CSV template',
    pick: 'Choose a CSV file',
    drop: 'or drop a file here',
    fileHelp: 'Required columns are line_id and address. The template shows the rest.',
    checking: 'Checking the file',
    readTitle: 'File checked',
    rowsRead: (n: number) => `${n} ${n === 1 ? 'row' : 'rows'} read`,
    rowsRejected: (n: number) => `${n} ${n === 1 ? 'row' : 'rows'} need attention`,
    problemsHeading: 'Row by row problems',
    problemsHelp: 'Rows listed here were left out. Fix them in your file and upload it again.',
    colRow: 'Row',
    colLine: 'Line ID',
    colMessage: 'Problem',
    noRow: 'File',
    allGood: 'Every row was read.',
    useIt: 'Use this inventory in the Water system view',
    metaHeading: 'About this file',
    nameLabel: 'File name',
    failed: 'The file could not be checked.',
    tooBig: 'This file is larger than the 2 MB the service accepts.',
  },

  errors: {
    generic: 'Something went wrong.',
    needsData: 'No inventory is loaded yet.',
  },

  footer: {
    line1: 'Planning aid built on a prototype. Not legal advice and not a regulatory determination.',
    line2: 'The rules decide compliance. The model only ranks which unknown lines to inspect first.',
  },
}
