*** Settings ***
Documentation       Słowa kluczowe REST API LubeLogger (RequestsLibrary).
Library             RequestsLibrary
Library             Collections
Variables           ../variables/config.py


*** Variables ***
${API_SESSION}      lubelogger_api


*** Keywords ***
Create Api Session
    Create Session    ${API_SESSION}    ${API_URL}    verify=${True}    disable_warnings=1

Get Vehicles Via Api
    ${response}=    GET On Session    ${API_SESSION}    /api/vehicles    expected_status=200
    RETURN    ${response.json()}

Get Vehicle Count Via Api
    ${vehicles}=    Get Vehicles Via Api
    ${count}=    Get Length    ${vehicles}
    RETURN    ${count}

Get Vehicles With Plate Via Api
    [Arguments]    ${plate}
    ${vehicles}=    Get Vehicles Via Api
    ${matching}=    Create List
    FOR    ${vehicle}    IN    @{vehicles}
        IF    $vehicle['licensePlate'] == $plate    Append To List    ${matching}    ${vehicle}
    END
    RETURN    ${matching}

Vehicle Should Exist Exactly Once Via Api
    [Arguments]    ${plate}    ${year}    ${make}    ${model}
    ${matching}=    Get Vehicles With Plate Via Api    ${plate}
    Length Should Be    ${matching}    1
    ${vehicle}=    Get From List    ${matching}    0
    Should Be Equal As Integers    ${vehicle['year']}    ${year}
    Should Be Equal As Strings    ${vehicle['make']}    ${make}
    Should Be Equal As Strings    ${vehicle['model']}    ${model}
    Should Be Equal As Strings    ${vehicle['licensePlate']}    ${plate}

Vehicle Should Not Exist Via Api
    [Arguments]    ${plate}
    ${matching}=    Get Vehicles With Plate Via Api    ${plate}
    Length Should Be    ${matching}    0

Post Gas Record Via Api
    [Arguments]    ${vehicle_id}    ${body}
    ${params}=    Create Dictionary    vehicleId=${vehicle_id}
    ${response}=    POST On Session    ${API_SESSION}    /api/vehicle/gasrecords/add    params=${params}
    ...    json=${body}    expected_status=any
    RETURN    ${response}

Get Gas Records Via Api
    [Arguments]    ${vehicle_id}
    ${params}=    Create Dictionary    vehicleId=${vehicle_id}
    ${response}=    GET On Session    ${API_SESSION}    /api/vehicle/gasrecords    params=${params}    expected_status=200
    RETURN    ${response.json()}

Post Reminder Via Api
    [Documentation]    Nie sprawdza statusu: FT-15 oczekuje odpowiedzi z success=false.
    [Arguments]    ${vehicle_id}    ${body}
    ${params}=    Create Dictionary    vehicleId=${vehicle_id}
    ${response}=    POST On Session    ${API_SESSION}    /api/vehicle/reminders/add    params=${params}
    ...    json=${body}    expected_status=any
    RETURN    ${response}

Get Reminders Via Api
    [Arguments]    ${vehicle_id}
    ${params}=    Create Dictionary    vehicleId=${vehicle_id}
    ${response}=    GET On Session    ${API_SESSION}    /api/vehicle/reminders    params=${params}    expected_status=200
    RETURN    ${response.json()}

Response Should Be Operation Failure
    [Arguments]    ${response}    ${expected_message}
    ${body}=    Set Variable    ${response.json()}
    Should Be Equal    ${body['success']}    ${False}
    Should Be Equal As Strings    ${body['message']}    ${expected_message}

Response Should Be Operation Success
    [Arguments]    ${response}    ${expected_message}
    Status Should Be    200    ${response}
    ${body}=    Set Variable    ${response.json()}
    Should Be Equal    ${body['success']}    ${True}
    Should Be Equal As Strings    ${body['message']}    ${expected_message}
