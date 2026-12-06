*** Settings ***
Documentation       Page Object: zakładka „Reminders” pojazdu i modal „Add New Reminder”.
Resource            ../common.resource


*** Variables ***
${REMINDER_MODAL_ID}                reminderRecordModal
${REMINDER_ADD_BUTTON}              xpath://div[@id='reminder-tab-pane']//button[normalize-space()='Add Reminder']
${REMINDER_COUNT_BADGE}             css:#reminder-tab-pane span[data-aggregate-type='count']
${REMINDER_DESCRIPTION}             css:#reminderRecordModal #reminderDescription
${REMINDER_METRIC_DATE}             css:#reminderRecordModal #reminderMetricDate
${REMINDER_METRIC_ODOMETER}         css:#reminderRecordModal #reminderMetricOdometer
${REMINDER_METRIC_BOTH}             css:#reminderRecordModal #reminderMetricBoth
${REMINDER_ODOMETER}                css:#reminderRecordModal #reminderMileage
${REMINDER_IS_RECURRING}            css:#reminderRecordModal #reminderIsRecurring
${REMINDER_FIXED_INTERVALS}         css:#reminderRecordModal #reminderFixedIntervals
${REMINDER_RECURRING_MILEAGE}       css:#reminderRecordModal #reminderRecurringMileage
${REMINDER_SAVE_BUTTON}             xpath://div[@id='reminderRecordModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Add New Reminder']
&{URGENCY_COUNTER_TYPES}            Past Due=pastdue-count    Very Urgent=veryurgent-count    Urgent=urgent-count    Not Urgent=noturgent-count


*** Keywords ***
Reminder List Should Be Empty
    Wait Until Element Is Visible    ${REMINDER_ADD_BUTTON}
    Element Text Should Be    ${REMINDER_COUNT_BADGE}    \# of Reminders: 0
    Page Should Not Contain Element    xpath://div[@id='reminder-tab-pane']//tbody/tr[@data-rowid]

Open Add Reminder Modal
    Click Button    ${REMINDER_ADD_BUTTON}
    Wait Until Modal Is Open    ${REMINDER_MODAL_ID}
    Element Should Contain    css:#reminderRecordModal .modal-title    Add New Reminder

Fill Odometer Reminder Form
    [Arguments]    ${description}    ${due_odometer}
    Type Into Field    ${REMINDER_DESCRIPTION}    ${description}
    Click Element    ${REMINDER_METRIC_ODOMETER}
    Type Into Field    ${REMINDER_ODOMETER}    ${due_odometer}

Configure Recurring Odometer Interval
    [Arguments]    ${interval_option_value}    ${fixed_intervals}=${False}
    Select Checkbox    ${REMINDER_IS_RECURRING}
    Wait Until Element Is Enabled    ${REMINDER_RECURRING_MILEAGE}
    Select From List By Value    ${REMINDER_RECURRING_MILEAGE}    ${interval_option_value}
    Set Checkbox State    ${REMINDER_FIXED_INTERVALS}    ${fixed_intervals}

Submit Reminder Form
    Click Button    ${REMINDER_SAVE_BUTTON}
    Wait Until Modal Is Closed    ${REMINDER_MODAL_ID}
    Wait Until Element Is Visible    ${REMINDER_ADD_BUTTON}

Add Odometer Reminder Via Ui
    [Arguments]    ${description}    ${due_odometer}
    Open Add Reminder Modal
    Fill Odometer Reminder Form    ${description}    ${due_odometer}
    Submit Reminder Form

Get Reminder Row Locator
    [Arguments]    ${description}
    RETURN    xpath://div[@id='reminder-tab-pane']//tbody/tr[@data-rowid][td[@data-column='description' and normalize-space()='${description}']]

Reminder Should Be Listed
    [Arguments]    ${description}
    ${row}=    Get Reminder Row Locator    ${description}
    Wait Until Page Contains Element    ${row}

Get Reminder Urgency
    [Arguments]    ${description}
    ${row}=    Get Reminder Row Locator    ${description}
    Wait Until Page Contains Element    ${row}
    ${urgency}=    Get Text    ${row}/td[@data-column='urgency']/span[contains(@class,'badge')]
    RETURN    ${urgency.strip()}

Reminder Urgency Should Be
    [Arguments]    ${description}    ${expected_urgency}
    ${urgency}=    Get Reminder Urgency    ${description}
    Should Be Equal As Strings    ${urgency}    ${expected_urgency}
    ...    msg=Przypomnienie '${description}': pilność '${urgency}', oczekiwano '${expected_urgency}'.    values=False

Get Reminder Metric Text
    [Arguments]    ${description}
    ${row}=    Get Reminder Row Locator    ${description}
    ${text}=    Get Text    ${row}/td[@data-column='metric']
    RETURN    ${text.strip()}

Urgency Counter Should Be
    [Arguments]    ${urgency}    ${expected_count}
    ${type}=    Get From Dictionary    ${URGENCY_COUNTER_TYPES}    ${urgency}
    Element Text Should Be    css:#reminder-tab-pane span[data-aggregate-type='${type}']    ${urgency}: ${expected_count}
