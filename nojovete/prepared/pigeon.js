
export let Pigeon = {


    // Офиси и автомати (АПС) на Pigeon Express — GET /?route=pigeon
    get_pigeon: async function (data, options) {
        let response = [];

        let endpoint = Helpers.combineRequest('pigeon', data);

        // Без кеш: кешът в браузъра не изтича, а докато бекендът няма route `pigeon`
        // отговорът е грешка и не бива да се запомня.
        let api = new ApiClass();
        await api.get(endpoint, false);


        if (!api.response) return response['internalError'] = 'No response from api for Pigeon.get_pigeon';


        response['keyName'] = 'pigeon_offices';
        // Само списък от офиси е валиден отговор; всичко друго (грешка, липсващ route) = няма офиси
        response['obj'] = Array.isArray(api.response) ? api.response : [];

        if (options !== undefined) {
            if ("keyName" in options && options['keyName'] != '' && options['keyName'] != null) response.keyName = options['keyName'];

            if ("initial" in options && options['initial'] == true) {
                return Handler.responseHandler(response);
            }
        }

        return response;

    },
}

window.Pigeon = Pigeon;
