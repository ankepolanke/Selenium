*** Settings ***
Documentation       Page Object: zakładka „Service Records” pojazdu, modal „Add New Service Record”
...                 i okno „Select Recurring Reminder”.
Resource            ../common.resource


*** Variables ***
${SERVICE_MODAL_ID}                 serviceRecordModal
${SERVICE_ADD_BUTTON}               xpath://div[@id='servicerecord-tab-pane']//button[normalize-space()='Add Service Record']
${SERVICE_DATE}                     css:#serviceRecordModal #serviceRecordDate
${SERVICE_ODOMETER}                 css:#serviceRecordModal #serviceRecordMileage
${SERVICE_DESCRIPTION}              css:#serviceRecordModal #serviceRecordDescription
${SERVICE_COST}                     css:#serviceRecordModal #serviceRecordCost
${SERVICE_SELECT_REMINDER_LINK}     xpath://div[@id='serviceRecordModal']//a[normalize-space()='Select Reminder']
${SERVICE_SAVE_BUTTON}              xpath://div[@id='serviceRecordModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Add New Service Record']
${RECURRING_REMINDER_SELECT}        css:.swal2-popup #recurringReminderInput


*** Keywords ***
Open Add Service Record Modal
    Click Button    ${SERVICE_ADD_BUTTON}
    Wait Until Modal Is Open    ${SERVICE_MODAL_ID}
    Element Should Contain    css:#serviceRecordModal .modal-title    Add New Service Record

Service Date Field Should Contain App Date
    [Arguments]    ${offset_days}=0
    ${value}=    Get Value    ${SERVICE_DATE}
    Ui Date Should Be App Date    ${value}    ${offset_days}

Fill Service Odometer
    [Arguments]    ${odometer}
    Type Into Field    ${SERVICE_ODOMETER}    ${odometer}

Select Recurring Reminder For Service
    [Arguments]    ${reminder_description}
    Click Element    ${SERVICE_SELECT_REMINDER_LINK}
    Wait Until Sweet Alert Is Open    Select Recurring Reminder
    ${option_value}=    Get Element Attribute
    ...    xpath://select[@id='recurringReminderInput']/option[@data-description='${reminder_description}']    value
    Select From List By Value    ${RECURRING_REMINDER_SELECT}    ${option_value}
    Confirm Sweet Alert
    Sweet Alert Should Be Closed

Service Description Should Be
    [Arguments]    ${expected}
    Textfield Value Should Be    ${SERVICE_DESCRIPTION}    ${expected}

Fill Service Cost
    [Arguments]    ${cost}
    Type Into Field    ${SERVICE_COST}    ${cost}

Submit Service Record Form
    Click Button    ${SERVICE_SAVE_BUTTON}
    Wait Until Modal Is Closed    ${SERVICE_MODAL_ID}

Get Service Row Locator
    [Arguments]    ${description}
    RETURN    xpath://div[@id='servicerecord-tab-pane']//tbody/tr[@data-rowid][td[@data-column='description' and normalize-space()='${description}']]

Service Record Should Have Values
    [Arguments]    ${description}    ${odometer}    ${cost}    ${date_offset_days}=0
    ${row}=    Get Service Row Locator    ${description}
    Wait Until Page Contains Element    ${row}
    ${date_text}=    Get Text    ${row}/td[@data-column='date']
    ${odometer_text}=    Get Text    ${row}/td[@data-column='odometer']
    ${cost_text}=    Get Text    ${row}/td[@data-column='cost']
    Ui Date Should Be App Date    ${date_text}    ${date_offset_days}
    Ui Number Should Be    ${odometer_text}    ${odometer}
    Ui Number Should Be    ${cost_text}    ${cost}
